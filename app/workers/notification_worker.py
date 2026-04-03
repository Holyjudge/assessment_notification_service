import asyncio
from celery import Celery
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

celery_app = Celery(
    "notification_worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_queue_max_priority=10,
    task_default_priority=5,
    worker_prefetch_multiplier=1,
)


def run_async(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(
    bind=True,
    max_retries=settings.MAX_RETRIES,
    name="process_notification",
)
def process_notification(self, notification_id: str):
    async def _process():
        from app.database import AsyncSessionLocal
        from app.repositories.notification_repo import NotificationRepository
        from app.services.channel_service import dispatch_channel
        from app.services.webhook_service import WebhookService
        from app.models.notification import StatusEnum
        from uuid import UUID

        async with AsyncSessionLocal() as db:
            repo = NotificationRepository(db)
            webhook_service = WebhookService(db)

            notification = await repo.get_by_id(UUID(notification_id))
            if not notification:
                logger.error("notification_not_found", notification_id=notification_id)
                return

            try:
                success = await dispatch_channel(
                    channel=notification.channel,
                    notification_id=str(notification.id),
                    user_id=notification.user_id,
                    subject=notification.subject or "",
                    body=notification.body,
                )

                if success:
                    await repo.update_status(notification.id, StatusEnum.sent)
                    await db.commit()
                    logger.info("notification_sent", notification_id=notification_id)

                    await webhook_service.fire(
                        user_id=notification.user_id,
                        payload={
                            "event": "notification.sent",
                            "notification_id": notification_id,
                            "channel": notification.channel,
                            "status": "sent",
                        },
                    )
                else:
                    raise Exception("Channel dispatch returned False")

            except Exception as e:
                await repo.increment_retry(notification.id)
                retry_count = notification.retry_count + 1

                if retry_count >= settings.MAX_RETRIES:
                    await repo.update_status(
                        notification.id,
                        StatusEnum.failed,
                        error_message=str(e),
                    )
                    await db.commit()
                    logger.error(
                        "notification_failed_permanently",
                        notification_id=notification_id,
                        error=str(e),
                    )
                else:
                    await db.commit()
                    delay = settings.RETRY_BASE_DELAY ** retry_count
                    logger.warning(
                        "notification_retrying",
                        notification_id=notification_id,
                        retry=retry_count,
                        delay=delay,
                    )
                    raise self.retry(exc=e, countdown=delay)

    run_async(_process())
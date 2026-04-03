from typing import List, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import Notification, StatusEnum, ChannelEnum
from app.repositories.notification_repo import NotificationRepository
from app.repositories.preference_repo import PreferenceRepository
from app.schemas.notification import NotificationCreate, NotificationBatchCreate
from app.services.template_service import TemplateService, render_template
from app.services.rate_limiter import is_rate_limited
from app.services.webhook_service import WebhookService
from app.utils.logger import get_logger

logger = get_logger(__name__)

CHANNEL_PREFERENCE_MAP = {
    ChannelEnum.email: "email_enabled",
    ChannelEnum.sms: "sms_enabled",
    ChannelEnum.push: "push_enabled",
}


class NotificationService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.notif_repo = NotificationRepository(db)
        self.pref_repo = PreferenceRepository(db)
        self.template_service = TemplateService(db)
        self.webhook_service = WebhookService(db)

    async def send(self, data: NotificationCreate) -> List[Notification]:
        # Rate limiting
        if await is_rate_limited(data.user_id):
            raise ValueError(f"Rate limit exceeded for user {data.user_id}")

        # Idempotency check
        if data.idempotency_key:
            existing = await self.notif_repo.get_by_idempotency_key(data.idempotency_key)
            if existing:
                logger.info("idempotent_request_skipped", key=data.idempotency_key)
                return [existing]

        # Resolve body from template if needed
        subject = data.subject or ""
        body = data.body or ""

        if data.template_id:
            subject, body = await self.template_service.render(data.template_id, data.template_vars)

        # Get user preferences
        prefs = await self.pref_repo.get_by_user_id(data.user_id)

        created = []
        for channel in data.channels:
            # Check preference
            if prefs:
                pref_field = CHANNEL_PREFERENCE_MAP.get(channel)
                if pref_field and not getattr(prefs, pref_field, True):
                    logger.info("channel_opted_out", user_id=data.user_id, channel=channel)
                    continue

            notification = Notification(
                user_id=data.user_id,
                channel=channel,
                priority=data.priority,
                subject=subject,
                body=body,
                template_id=data.template_id,
                template_vars=data.template_vars,
                idempotency_key=data.idempotency_key if len(data.channels) == 1 else None,
                metadata_=data.metadata_,
                status=StatusEnum.pending,
            )
            notification = await self.notif_repo.create(notification)
            created.append(notification)

            # Enqueue Celery task
            from app.workers.notification_worker import process_notification
            process_notification.apply_async(
                args=[str(notification.id)],
                priority=self._celery_priority(data.priority),
            )

        return created

    async def send_batch(self, data: NotificationBatchCreate) -> dict:
        results = {"queued": 0, "skipped": 0, "errors": []}
        for user_id in data.user_ids:
            try:
                single = NotificationCreate(
                    user_id=user_id,
                    channels=data.channels,
                    priority=data.priority,
                    subject=data.subject,
                    body=data.body,
                    template_id=data.template_id,
                    template_vars=data.template_vars,
                )
                notifications = await self.send(single)
                results["queued"] += len(notifications)
            except ValueError as e:
                results["skipped"] += 1
                results["errors"].append({"user_id": user_id, "reason": str(e)})
        return results

    async def get_notification(self, notification_id: UUID) -> Optional[Notification]:
        return await self.notif_repo.get_by_id(notification_id)

    async def get_user_notifications(self, user_id: str, page: int, page_size: int, status: Optional[str], channel: Optional[str]):
        return await self.notif_repo.get_by_user_id(user_id, page, page_size, status, channel)

    async def get_analytics(self, channel: Optional[str], from_date, to_date):
        return await self.notif_repo.get_analytics(channel, from_date, to_date)

    def _celery_priority(self, priority: str) -> int:
        return {"critical": 9, "high": 7, "normal": 5, "low": 1}.get(priority, 5)
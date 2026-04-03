import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.webhook_repo import WebhookRepository
from app.models.webhook import Webhook
from app.schemas.webhook import WebhookCreate
from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


class WebhookService:
    def __init__(self, db: AsyncSession):
        self.repo = WebhookRepository(db)

    async def register(self, user_id: str, data: WebhookCreate) -> Webhook:
        webhook = Webhook(
            user_id=user_id,
            url=str(data.url),
            secret=data.secret,
        )
        return await self.repo.create(webhook)

    async def list_for_user(self, user_id: str):
        return await self.repo.get_by_user_id(user_id)

    async def delete(self, webhook_id) -> bool:
        return await self.repo.delete(webhook_id)

    async def fire(self, user_id: str, payload: dict):
        webhooks = await self.repo.get_by_user_id(user_id)
        for webhook in webhooks:
            try:
                async with httpx.AsyncClient(timeout=settings.WEBHOOK_TIMEOUT_SECONDS) as client:
                    response = await client.post(webhook.url, json=payload)
                    logger.info(
                        "webhook_fired",
                        user_id=user_id,
                        url=webhook.url,
                        status_code=response.status_code,
                    )
            except Exception as e:
                logger.error("webhook_fire_failed", url=webhook.url, error=str(e))
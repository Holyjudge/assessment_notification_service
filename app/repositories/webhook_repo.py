from uuid import UUID
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.webhook import Webhook


class WebhookRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, webhook: Webhook) -> Webhook:
        self.db.add(webhook)
        await self.db.flush()
        await self.db.refresh(webhook)
        return webhook

    async def get_by_user_id(self, user_id: str) -> List[Webhook]:
        result = await self.db.execute(
            select(Webhook).where(Webhook.user_id == user_id, Webhook.is_active == True)
        )
        return result.scalars().all()

    async def get_by_id(self, webhook_id: UUID) -> Optional[Webhook]:
        result = await self.db.execute(
            select(Webhook).where(Webhook.id == webhook_id)
        )
        return result.scalar_one_or_none()

    async def delete(self, webhook_id: UUID) -> bool:
        webhook = await self.get_by_id(webhook_id)
        if not webhook:
            return False
        webhook.is_active = False
        await self.db.flush()
        return True
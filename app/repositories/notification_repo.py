from uuid import UUID
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.notification import Notification, StatusEnum, PriorityEnum


class NotificationRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, notification: Notification) -> Notification:
        self.db.add(notification)
        await self.db.flush()
        await self.db.refresh(notification)
        return notification

    async def get_by_id(self, notification_id: UUID) -> Optional[Notification]:
        result = await self.db.execute(
            select(Notification).where(Notification.id == notification_id)
        )
        return result.scalar_one_or_none()

    async def get_by_idempotency_key(self, key: str) -> Optional[Notification]:
        result = await self.db.execute(
            select(Notification).where(Notification.idempotency_key == key)
        )
        return result.scalar_one_or_none()

    async def get_by_user_id(
        self,
        user_id: str,
        page: int = 1,
        page_size: int = 20,
        status: Optional[str] = None,
        channel: Optional[str] = None,
    ) -> tuple[List[Notification], int]:
        query = select(Notification).where(Notification.user_id == user_id)
        count_query = select(func.count()).where(Notification.user_id == user_id)

        if status:
            query = query.where(Notification.status == status)
            count_query = count_query.select_from(Notification).where(
                Notification.user_id == user_id, Notification.status == status
            )
        if channel:
            query = query.where(Notification.channel == channel)
            count_query = count_query.select_from(Notification).where(
                Notification.user_id == user_id, Notification.channel == channel
            )

        query = query.order_by(Notification.created_at.desc())
        query = query.offset((page - 1) * page_size).limit(page_size)

        result = await self.db.execute(query)
        count_result = await self.db.execute(count_query)

        return result.scalars().all(), count_result.scalar()

    async def update_status(
        self,
        notification_id: UUID,
        status: StatusEnum,
        error_message: Optional[str] = None,
    ) -> Optional[Notification]:
        notification = await self.get_by_id(notification_id)
        if not notification:
            return None
        notification.status = status
        if error_message:
            notification.error_message = error_message
        if status == StatusEnum.sent:
            from datetime import datetime
            notification.sent_at = datetime.utcnow()
        await self.db.flush()
        await self.db.refresh(notification)
        return notification

    async def increment_retry(self, notification_id: UUID) -> Optional[Notification]:
        notification = await self.get_by_id(notification_id)
        if not notification:
            return None
        notification.retry_count += 1
        await self.db.flush()
        await self.db.refresh(notification)
        return notification

    async def get_analytics(
        self,
        channel: Optional[str] = None,
        from_date=None,
        to_date=None,
    ) -> List[dict]:
        query = select(
            Notification.channel,
            Notification.status,
            func.count(Notification.id).label("count"),
        ).group_by(Notification.channel, Notification.status)

        if channel:
            query = query.where(Notification.channel == channel)
        if from_date:
            query = query.where(Notification.created_at >= from_date)
        if to_date:
            query = query.where(Notification.created_at <= to_date)

        result = await self.db.execute(query)
        rows = result.all()
        return [{"channel": r.channel, "status": r.status, "count": r.count} for r in rows]
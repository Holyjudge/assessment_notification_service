from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.user_preference import UserPreference


class PreferenceRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_user_id(self, user_id: str) -> Optional[UserPreference]:
        result = await self.db.execute(
            select(UserPreference).where(UserPreference.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def upsert(self, user_id: str, email_enabled: bool, sms_enabled: bool, push_enabled: bool) -> UserPreference:
        pref = await self.get_by_user_id(user_id)
        if pref:
            pref.email_enabled = email_enabled
            pref.sms_enabled = sms_enabled
            pref.push_enabled = push_enabled
        else:
            pref = UserPreference(
                user_id=user_id,
                email_enabled=email_enabled,
                sms_enabled=sms_enabled,
                push_enabled=push_enabled,
            )
            self.db.add(pref)
        await self.db.flush()
        await self.db.refresh(pref)
        return pref
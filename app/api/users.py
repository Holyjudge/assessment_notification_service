from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.database import get_db
from app.schemas.notification import NotificationListResponse
from app.schemas.user_preference import UserPreferenceUpdate, UserPreferenceResponse
from app.services.notification_service import NotificationService
from app.repositories.preference_repo import PreferenceRepository
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/{user_id}/notifications", response_model=NotificationListResponse)
async def get_user_notifications(
    user_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None),
    channel: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    service = NotificationService(db)
    notifications, total = await service.get_user_notifications(
        user_id, page, page_size, status, channel
    )
    return NotificationListResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=notifications,
    )


@router.post("/{user_id}/preferences", response_model=UserPreferenceResponse)
async def set_user_preferences(
    user_id: str,
    payload: UserPreferenceUpdate,
    db: AsyncSession = Depends(get_db),
):
    repo = PreferenceRepository(db)
    pref = await repo.upsert(
        user_id=user_id,
        email_enabled=payload.email_enabled,
        sms_enabled=payload.sms_enabled,
        push_enabled=payload.push_enabled,
    )
    return pref


@router.get("/{user_id}/preferences", response_model=UserPreferenceResponse)
async def get_user_preferences(user_id: str, db: AsyncSession = Depends(get_db)):
    repo = PreferenceRepository(db)
    pref = await repo.get_by_user_id(user_id)
    if not pref:
        raise HTTPException(status_code=404, detail="Preferences not found for this user")
    return pref
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from typing import Optional

from app.database import get_db
from app.schemas.notification import (
    NotificationCreate,
    NotificationBatchCreate,
    NotificationResponse,
    NotificationListResponse,
)
from app.services.notification_service import NotificationService
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.post("", status_code=status.HTTP_202_ACCEPTED, response_model=list[NotificationResponse])
async def send_notification(payload: NotificationCreate, db: AsyncSession = Depends(get_db)):
    service = NotificationService(db)
    try:
        notifications = await service.send(payload)
        if not notifications:
            raise HTTPException(status_code=400, detail="All channels opted out by user preferences")
        return notifications
    except ValueError as e:
        raise HTTPException(status_code=429 if "Rate limit" in str(e) else 400, detail=str(e))


@router.post("/batch", status_code=status.HTTP_202_ACCEPTED)
async def send_batch_notification(payload: NotificationBatchCreate, db: AsyncSession = Depends(get_db)):
    service = NotificationService(db)
    result = await service.send_batch(payload)
    return result


@router.get("/{notification_id}", response_model=NotificationResponse)
async def get_notification(notification_id: UUID, db: AsyncSession = Depends(get_db)):
    service = NotificationService(db)
    notification = await service.get_notification(notification_id)
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    return notification
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.database import get_db
from app.schemas.webhook import WebhookCreate, WebhookResponse
from app.services.webhook_service import WebhookService
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/users", tags=["Webhooks"])


@router.post("/{user_id}/webhooks", status_code=status.HTTP_201_CREATED, response_model=WebhookResponse)
async def register_webhook(
    user_id: str,
    payload: WebhookCreate,
    db: AsyncSession = Depends(get_db),
):
    service = WebhookService(db)
    return await service.register(user_id, payload)


@router.get("/{user_id}/webhooks", response_model=list[WebhookResponse])
async def list_webhooks(user_id: str, db: AsyncSession = Depends(get_db)):
    service = WebhookService(db)
    return await service.list_for_user(user_id)


@router.delete("/{user_id}/webhooks/{webhook_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_webhook(user_id: str, webhook_id: UUID, db: AsyncSession = Depends(get_db)):
    service = WebhookService(db)
    deleted = await service.delete(webhook_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Webhook not found")
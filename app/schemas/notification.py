from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any
from uuid import UUID
from datetime import datetime
from app.models.notification import ChannelEnum, PriorityEnum, StatusEnum


class NotificationCreate(BaseModel):
    user_id: str = Field(..., min_length=1, max_length=255)
    channels: List[ChannelEnum] = Field(..., min_items=1)
    priority: PriorityEnum = PriorityEnum.normal
    subject: Optional[str] = Field(None, max_length=500)
    body: Optional[str] = None
    template_id: Optional[str] = None
    template_vars: Optional[Dict[str, Any]] = None
    idempotency_key: Optional[str] = Field(None, max_length=255)
    metadata_: Optional[Dict[str, Any]] = Field(None, alias="metadata")

    @validator("body")
    def body_or_template_required(cls, v, values):
        if not v and not values.get("template_id"):
            raise ValueError("Either body or template_id must be provided")
        return v

    class Config:
        populate_by_name = True


class NotificationBatchCreate(BaseModel):
    user_ids: List[str] = Field(..., min_items=1, max_items=1000)
    channels: List[ChannelEnum] = Field(..., min_items=1)
    priority: PriorityEnum = PriorityEnum.normal
    subject: Optional[str] = Field(None, max_length=500)
    body: Optional[str] = None
    template_id: Optional[str] = None
    template_vars: Optional[Dict[str, Any]] = None
    metadata_: Optional[Dict[str, Any]] = Field(None, alias="metadata")

    class Config:
        populate_by_name = True


class NotificationResponse(BaseModel):
    id: UUID
    user_id: str
    channel: ChannelEnum
    priority: PriorityEnum
    status: StatusEnum
    subject: Optional[str]
    body: str
    template_id: Optional[str]
    idempotency_key: Optional[str]
    retry_count: int
    error_message: Optional[str]
    created_at: datetime
    updated_at: datetime
    sent_at: Optional[datetime]

    class Config:
        from_attributes = True


class NotificationListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[NotificationResponse]
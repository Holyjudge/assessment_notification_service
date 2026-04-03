from pydantic import BaseModel, Field
from typing import Optional
from uuid import UUID
from datetime import datetime
from app.models.notification import ChannelEnum


class TemplateCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    subject: Optional[str] = Field(None, max_length=500)
    body: str = Field(..., min_length=1)
    channel: ChannelEnum


class TemplateUpdate(BaseModel):
    subject: Optional[str] = Field(None, max_length=500)
    body: Optional[str] = None
    is_active: Optional[bool] = None


class TemplateResponse(BaseModel):
    id: UUID
    name: str
    subject: Optional[str]
    body: str
    channel: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
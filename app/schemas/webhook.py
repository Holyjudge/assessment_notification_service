from pydantic import BaseModel, HttpUrl, Field
from typing import Optional
from uuid import UUID
from datetime import datetime


class WebhookCreate(BaseModel):
    url: HttpUrl
    secret: Optional[str] = Field(None, max_length=255)


class WebhookResponse(BaseModel):
    id: UUID
    user_id: str
    url: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
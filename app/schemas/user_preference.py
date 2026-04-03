from pydantic import BaseModel
from uuid import UUID
from datetime import datetime


class UserPreferenceUpdate(BaseModel):
    email_enabled: bool = True
    sms_enabled: bool = True
    push_enabled: bool = True


class UserPreferenceResponse(BaseModel):
    id: UUID
    user_id: str
    email_enabled: bool
    sms_enabled: bool
    push_enabled: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
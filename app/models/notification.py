import uuid
from datetime import datetime
from sqlalchemy import String, Text, Integer, DateTime, Enum as SAEnum, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
import enum


class ChannelEnum(str, enum.Enum):
    email = "email"
    sms = "sms"
    push = "push"


class PriorityEnum(str, enum.Enum):
    critical = "critical"
    high = "high"
    normal = "normal"
    low = "low"


class StatusEnum(str, enum.Enum):
    pending = "pending"
    sent = "sent"
    delivered = "delivered"
    failed = "failed"


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    channel: Mapped[str] = mapped_column(
        SAEnum(ChannelEnum, name="channel_enum"), nullable=False
    )
    priority: Mapped[str] = mapped_column(
        SAEnum(PriorityEnum, name="priority_enum"), nullable=False, default="normal"
    )
    status: Mapped[str] = mapped_column(
        SAEnum(StatusEnum, name="status_enum"), nullable=False, default="pending"
    )
    subject: Mapped[str] = mapped_column(String(500), nullable=True)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    template_id: Mapped[str] = mapped_column(String(255), nullable=True)
    template_vars: Mapped[dict] = mapped_column(JSON, nullable=True)
    idempotency_key: Mapped[str] = mapped_column(
        String(255), nullable=True, unique=True, index=True
    )
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str] = mapped_column(Text, nullable=True)
    metadata_: Mapped[dict] = mapped_column("metadata", JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
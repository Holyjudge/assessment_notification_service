import asyncio
from app.models.notification import ChannelEnum
from app.services.circuit_breaker import email_breaker, sms_breaker, push_breaker
from app.utils.logger import get_logger

logger = get_logger(__name__)


def _mock_send_email(notification_id: str, user_id: str, subject: str, body: str):
    logger.info("mock_email_sent", notification_id=notification_id, user_id=user_id, subject=subject)
    return True


def _mock_send_sms(notification_id: str, user_id: str, body: str):
    logger.info("mock_sms_sent", notification_id=notification_id, user_id=user_id)
    return True


def _mock_send_push(notification_id: str, user_id: str, body: str):
    logger.info("mock_push_sent", notification_id=notification_id, user_id=user_id)
    return True


async def dispatch_channel(channel: str, notification_id: str, user_id: str, subject: str, body: str) -> bool:
    try:
        if channel == ChannelEnum.email:
            email_breaker.call(_mock_send_email, notification_id, user_id, subject, body)
        elif channel == ChannelEnum.sms:
            sms_breaker.call(_mock_send_sms, notification_id, user_id, body)
        elif channel == ChannelEnum.push:
            push_breaker.call(_mock_send_push, notification_id, user_id, body)
        else:
            raise ValueError(f"Unknown channel: {channel}")
        return True
    except Exception as e:
        logger.error("channel_dispatch_failed", channel=channel, notification_id=notification_id, error=str(e))
        return False
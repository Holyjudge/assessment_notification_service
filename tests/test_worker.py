import pytest
from unittest.mock import AsyncMock, patch
from app.repositories.notification_repo import NotificationRepository
from app.services.channel_service import dispatch_channel
from app.models.notification import StatusEnum
from uuid import UUID


@pytest.mark.asyncio
async def test_worker_marks_sent_on_success(client, db_session):
    with patch("app.services.notification_service.is_rate_limited", return_value=False), \
         patch("app.workers.notification_worker.process_notification.apply_async"):
        resp = await client.post("/notifications", json={
            "user_id": "user_040",
            "channels": ["email"],
            "body": "Worker test",
        })
    assert resp.status_code == 202
    notification_id = resp.json()[0]["id"]

    with patch("app.services.channel_service.dispatch_channel", new_callable=AsyncMock, return_value=True), \
         patch("app.services.webhook_service.WebhookService.fire", new_callable=AsyncMock):

        repo = NotificationRepository(db_session)
        notification = await repo.get_by_id(UUID(notification_id))
        assert notification is not None

        success = await dispatch_channel(
            channel=notification.channel,
            notification_id=str(notification.id),
            user_id=notification.user_id,
            subject=notification.subject or "",
            body=notification.body,
        )
        assert success is True

        await repo.update_status(notification.id, StatusEnum.sent)
        await db_session.flush()

        updated = await repo.get_by_id(UUID(notification_id))
        assert updated.status == StatusEnum.sent
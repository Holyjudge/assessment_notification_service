import pytest
from unittest.mock import patch


@pytest.mark.asyncio
async def test_analytics_empty(client):
    response = await client.get("/analytics/notifications")
    assert response.status_code == 200
    assert "analytics" in response.json()


@pytest.mark.asyncio
async def test_analytics_after_notifications(client):
    with patch("app.services.notification_service.is_rate_limited", return_value=False), \
         patch("app.workers.notification_worker.process_notification.apply_async"):
        await client.post("/notifications", json={
            "user_id": "user_030",
            "channels": ["email"],
            "body": "Analytics test",
        })
    response = await client.get("/analytics/notifications")
    assert response.status_code == 200
    data = response.json()["analytics"]
    assert any(item["channel"] == "email" for item in data)
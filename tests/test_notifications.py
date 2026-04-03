import pytest
from unittest.mock import patch, AsyncMock


@pytest.mark.asyncio
async def test_send_notification_success(client):
    with patch("app.services.notification_service.is_rate_limited", return_value=False), \
         patch("app.workers.notification_worker.process_notification.apply_async"):
        response = await client.post("/notifications", json={
            "user_id": "user_001",
            "channels": ["email"],
            "priority": "normal",
            "subject": "Test Subject",
            "body": "Hello, this is a test notification",
        })
    assert response.status_code == 202
    data = response.json()
    assert len(data) == 1
    assert data[0]["user_id"] == "user_001"
    assert data[0]["channel"] == "email"
    assert data[0]["status"] == "pending"


@pytest.mark.asyncio
async def test_send_notification_idempotency(client):
    with patch("app.services.notification_service.is_rate_limited", return_value=False), \
         patch("app.workers.notification_worker.process_notification.apply_async"):
        payload = {
            "user_id": "user_002",
            "channels": ["sms"],
            "priority": "high",
            "body": "Idempotent message",
            "idempotency_key": "unique-key-001",
        }
        r1 = await client.post("/notifications", json=payload)
        r2 = await client.post("/notifications", json=payload)

    assert r1.status_code == 202
    assert r2.status_code == 202
    assert r1.json()[0]["id"] == r2.json()[0]["id"]


@pytest.mark.asyncio
async def test_send_notification_rate_limited(client):
    with patch("app.services.notification_service.is_rate_limited", return_value=True):
        response = await client.post("/notifications", json={
            "user_id": "user_003",
            "channels": ["push"],
            "body": "Should be blocked",
        })
    assert response.status_code == 429


@pytest.mark.asyncio
async def test_get_notification_not_found(client):
    response = await client.get("/notifications/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_notification_by_id(client):
    with patch("app.services.notification_service.is_rate_limited", return_value=False), \
         patch("app.workers.notification_worker.process_notification.apply_async"):
        create_resp = await client.post("/notifications", json={
            "user_id": "user_004",
            "channels": ["email"],
            "body": "Fetch me by ID",
        })
    notification_id = create_resp.json()[0]["id"]
    get_resp = await client.get(f"/notifications/{notification_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == notification_id


@pytest.mark.asyncio
async def test_send_multichannel(client):
    with patch("app.services.notification_service.is_rate_limited", return_value=False), \
         patch("app.workers.notification_worker.process_notification.apply_async"):
        response = await client.post("/notifications", json={
            "user_id": "user_005",
            "channels": ["email", "sms", "push"],
            "body": "Broadcast message",
        })
    assert response.status_code == 202
    assert len(response.json()) == 3
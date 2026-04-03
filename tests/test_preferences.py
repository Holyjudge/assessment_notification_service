import pytest


@pytest.mark.asyncio
async def test_set_and_get_preferences(client):
    response = await client.post("/users/user_010/preferences", json={
        "email_enabled": True,
        "sms_enabled": False,
        "push_enabled": True,
    })
    assert response.status_code == 200
    data = response.json()
    assert data["sms_enabled"] is False

    get_resp = await client.get("/users/user_010/preferences")
    assert get_resp.status_code == 200
    assert get_resp.json()["sms_enabled"] is False


@pytest.mark.asyncio
async def test_get_preferences_not_found(client):
    response = await client.get("/users/nonexistent_user/preferences")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_opted_out_channel_skipped(client):
    await client.post("/users/user_011/preferences", json={
        "email_enabled": False,
        "sms_enabled": True,
        "push_enabled": True,
    })
    from unittest.mock import patch
    with patch("app.services.notification_service.is_rate_limited", return_value=False), \
         patch("app.workers.notification_worker.process_notification.apply_async"):
        response = await client.post("/notifications", json={
            "user_id": "user_011",
            "channels": ["email"],
            "body": "Should be skipped",
        })
    assert response.status_code == 400
import pytest


@pytest.mark.asyncio
async def test_create_and_list_template(client):
    response = await client.post("/templates", json={
        "name": "welcome_email",
        "subject": "Welcome {{name}}",
        "body": "Hello {{name}}, welcome to our platform!",
        "channel": "email",
    })
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "welcome_email"

    list_resp = await client.get("/templates")
    assert list_resp.status_code == 200
    assert any(t["name"] == "welcome_email" for t in list_resp.json())


@pytest.mark.asyncio
async def test_duplicate_template_rejected(client):
    await client.post("/templates", json={
        "name": "order_shipped",
        "body": "Your order {{order_id}} has shipped",
        "channel": "sms",
    })
    response = await client.post("/templates", json={
        "name": "order_shipped",
        "body": "Duplicate template",
        "channel": "sms",
    })
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_send_notification_with_template(client):
    await client.post("/templates", json={
        "name": "otp_template",
        "body": "Your OTP is {{otp}}",
        "channel": "sms",
    })
    from unittest.mock import patch
    with patch("app.services.notification_service.is_rate_limited", return_value=False), \
         patch("app.workers.notification_worker.process_notification.apply_async"):
        response = await client.post("/notifications", json={
            "user_id": "user_020",
            "channels": ["sms"],
            "template_id": "otp_template",
            "template_vars": {"otp": "998877"},
        })
    assert response.status_code == 202
    assert "998877" in response.json()[0]["body"]
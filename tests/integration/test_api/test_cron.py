"""Integration tests for internal cron endpoints."""
from unittest.mock import patch


def test_cron_reminders_requires_token_in_production(client, monkeypatch):
    monkeypatch.setattr("app.core.config.settings.DEBUG", False)
    monkeypatch.setattr("app.core.config.settings.JWT_SECRET", "prod-secret")

    response = client.post("/internal/cron/reminders")
    assert response.status_code == 403

    response = client.post(
        "/internal/cron/reminders",
        headers={"X-Cron-Token": "prod-secret"},
    )
    assert response.status_code == 200


@patch(
    "app.routers.cron.dispatch_due_reminders",
    return_value={
        "checked": 2,
        "sent": 0,
        "skipped": 2,
        "skipped_no_telegram": 0,
        "skipped_not_due": 2,
        "skipped_already_sent": 0,
        "errors": 0,
    },
)
def test_cron_reminders_returns_dispatch_stats(mock_dispatch, client):
    response = client.post("/internal/cron/reminders")
    assert response.status_code == 200
    body = response.json()
    assert body["checked"] == 2
    assert body["sent"] == 0
    assert body["skipped_not_due"] == 2
    mock_dispatch.assert_called_once()

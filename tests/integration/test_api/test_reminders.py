"""Integration tests for reminders API (FR-07)."""
from datetime import datetime, time

import pytest

from app.domain.models import SleepReminder


@pytest.fixture
def test_reminder(test_session, test_user):
    """Persisted reminder for update/delete tests."""
    reminder = SleepReminder(
        user_id=test_user.id,
        time_local=time(22, 0),
        tz="Europe/Kyiv",
        enabled=True,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    test_session.add(reminder)
    test_session.commit()
    test_session.refresh(reminder)
    return reminder


def test_list_reminders_no_trailing_slash(client, auth_headers):
    """List endpoint works without trailing slash."""
    response = client.get("/reminders", headers=auth_headers)
    assert response.status_code == 200
    assert response.json() == []


def test_create_reminder_no_trailing_slash(client, auth_headers):
    """Create reminder and verify it appears in the list."""
    response = client.post(
        "/reminders",
        headers=auth_headers,
        json={"time_local": "22:00", "tz": "Europe/Kyiv", "enabled": True},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["time_local"] in ("22:00:00", "22:00")
    assert body["tz"] == "Europe/Kyiv"
    assert body["enabled"] is True

    listed = client.get("/reminders", headers=auth_headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1


def test_update_reminder(client, auth_headers, test_reminder):
    """Reminder time and timezone can be updated."""
    response = client.patch(
        f"/reminders/{test_reminder.id}",
        headers=auth_headers,
        json={"time_local": "23:30", "tz": "Europe/London"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["time_local"] in ("23:30:00", "23:30")
    assert body["tz"] == "Europe/London"


def test_toggle_reminder_enabled(client, auth_headers, test_reminder):
    """Reminder can be disabled via PATCH."""
    response = client.patch(
        f"/reminders/{test_reminder.id}",
        headers=auth_headers,
        json={"enabled": False},
    )
    assert response.status_code == 200
    assert response.json()["enabled"] is False


def test_delete_reminder(client, auth_headers, test_reminder):
    """Reminder can be deleted."""
    response = client.delete(
        f"/reminders/{test_reminder.id}", headers=auth_headers
    )
    assert response.status_code == 204
    listed = client.get("/reminders", headers=auth_headers)
    assert listed.json() == []


def test_update_reminder_not_found(client, auth_headers):
    """Updating unknown reminder returns 404."""
    response = client.patch(
        "/reminders/99999",
        headers=auth_headers,
        json={"enabled": False},
    )
    assert response.status_code == 404


def test_reminders_unauthorized(client):
    """Reminders endpoints require authentication."""
    assert client.get("/reminders").status_code == 401
    assert client.post(
        "/reminders",
        json={"time_local": "22:00", "tz": "Europe/Kyiv", "enabled": True},
    ).status_code == 401

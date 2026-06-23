"""Integration tests for /advice endpoint (FR-11)."""
from datetime import date, datetime, timedelta
from unittest.mock import patch

from app.domain.models import SleepSession


def test_advice_no_data(client, auth_headers):
    """User with no recent sessions gets a placeholder message."""
    response = client.get("/advice", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["advice"] == "No data yet"


def test_advice_success(client, auth_headers, test_user, test_session):
    """Advice is generated from recent sessions when AI returns text."""
    today = date.today()
    start = datetime.combine(today - timedelta(days=1), datetime.min.time()).replace(
        hour=22, minute=0
    )
    end = datetime.combine(today, datetime.min.time()).replace(hour=7, minute=0)
    session = SleepSession(
        user_id=test_user.id,
        start=start,
        end=end,
        quality=4,
        duration_minutes=540,
    )
    test_session.add(session)
    test_session.commit()

    with patch("app.routers.advice.generate_sleep_advice") as mock_advice:
        mock_advice.return_value = "Try to keep a consistent bedtime."
        response = client.get("/advice", headers=auth_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["avg_hours"] == 9.0
    assert body["advice"] == "Try to keep a consistent bedtime."
    assert "advice_summary" in body
    mock_advice.assert_called_once()


def test_advice_unauthorized(client):
    """Advice requires authentication."""
    assert client.get("/advice").status_code == 401

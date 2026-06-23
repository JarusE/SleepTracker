"""Integration tests for /coach endpoints (FR-10)."""
import json
from datetime import date, datetime, timedelta
from unittest.mock import patch

from app.domain.models import SleepSession


def _add_weekly_sessions(test_session, test_user):
    for i in range(3):
        day = date.today() - timedelta(days=3 - i)
        start = datetime.combine(day, datetime.min.time()).replace(hour=22, minute=0)
        end = datetime.combine(day + timedelta(days=1), datetime.min.time()).replace(
            hour=7, minute=0
        )
        test_session.add(
            SleepSession(
                user_id=test_user.id,
                start=start,
                end=end,
                quality=4,
                duration_minutes=540,
            )
        )
    test_session.commit()


def test_coach_report_no_data(client, auth_headers):
    """Weekly report returns 404 when user has no recent sessions."""
    response = client.get("/coach/report", headers=auth_headers)
    assert response.status_code == 404


@patch("app.routers.coach.generate_sleep_advice_with_status")
def test_coach_report_success(mock_ai, client, auth_headers, test_user, test_session):
    """Weekly coach report parses AI JSON and returns summary fields."""
    _add_weekly_sessions(test_session, test_user)
    mock_ai.return_value = {
        "text": json.dumps(
            {
                "summary": "Solid week of sleep.",
                "report": "You averaged about nine hours. Keep it up.",
            }
        ),
        "ai_status": "ok",
    }
    response = client.get("/coach/report", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["avg_hours"] == 9.0
    assert "Solid week" in body["report_summary"]
    assert body["ai_status"] == "ok"


def test_coach_report_unauthorized(client):
    """Coach report requires authentication."""
    assert client.get("/coach/report").status_code == 401

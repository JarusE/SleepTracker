"""Integration tests for /export endpoints (FR-13)."""
import json
from datetime import date, datetime, timedelta

from app.domain.models import SleepSession


def _recent_session(test_session, test_user):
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
        notes="Restful night",
    )
    test_session.add(session)
    test_session.commit()
    return session


def test_export_csv(client, auth_headers, test_user, test_session):
    """CSV export returns attachment with header and session row."""
    _recent_session(test_session, test_user)
    response = client.get("/export/csv?days=30", headers=auth_headers)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "attachment" in response.headers.get("content-disposition", "")
    lines = response.text.strip().splitlines()
    assert lines[0].startswith("Date Start")
    assert len(lines) >= 2
    assert "Restful night" in response.text


def test_export_json(client, auth_headers, test_user, test_session):
    """JSON export returns structured session list."""
    _recent_session(test_session, test_user)
    response = client.get("/export/json?days=30", headers=auth_headers)
    assert response.status_code == 200
    assert "application/json" in response.headers["content-type"]
    data = json.loads(response.text)
    assert data["total_sessions"] == 1
    assert data["period_days"] == 30
    assert len(data["sessions"]) == 1
    assert data["sessions"][0]["quality"] == 4
    assert data["sessions"][0]["duration_minutes"] == 540


def test_export_empty(client, auth_headers):
    """Export with no sessions still returns valid empty payload."""
    csv_resp = client.get("/export/csv?days=7", headers=auth_headers)
    assert csv_resp.status_code == 200
    assert csv_resp.text.strip().splitlines()[0].startswith("Date Start")

    json_resp = client.get("/export/json?days=7", headers=auth_headers)
    assert json_resp.status_code == 200
    assert json.loads(json_resp.text)["total_sessions"] == 0


def test_export_days_validation(client, auth_headers):
    """Days parameter is validated for export endpoints."""
    assert client.get("/export/csv?days=0", headers=auth_headers).status_code == 422
    assert client.get("/export/json?days=400", headers=auth_headers).status_code == 422


def test_export_unauthorized(client):
    """Export requires authentication."""
    assert client.get("/export/csv").status_code == 401
    assert client.get("/export/json").status_code == 401

"""
Integration tests for stats API endpoints.
"""
from datetime import datetime, timedelta

import pytest

from app.domain.models import SleepSession


def test_weekly_stats_empty(client, auth_headers):
    """Test weekly stats when user has no sessions."""
    response = client.get("/stats/weekly", headers=auth_headers)
    assert response.status_code == 200
    assert response.json() == []


def test_weekly_stats(client, auth_headers, test_sleep_session):
    """Test weekly stats returns list of date/avg_minutes."""
    response = client.get("/stats/weekly", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    if data:
        assert "date" in data[0]
        assert "avg_minutes" in data[0]


def test_stats_chart(client, auth_headers, test_sleep_session):
    """Test chart endpoint returns range_days, data, and summary."""
    response = client.get("/stats/chart?days=7", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert "range_days" in body
    assert body["range_days"] == 7
    assert "data" in body
    assert isinstance(body["data"], list)
    assert len(body["data"]) == 7
    assert "summary" in body
    summary = body["summary"]
    assert "total_sessions" in summary
    assert "avg_sleep_hours" in summary
    assert "avg_quality" in summary
    assert isinstance(summary["total_sessions"], int)


def test_chart_image_png(client, auth_headers, test_session, test_user):
    """Chart image must return PNG (Decimal/float mix must not 500)."""
    now = datetime.now().replace(microsecond=0)
    test_session.add(
        SleepSession(
            user_id=test_user.id,
            start=now - timedelta(hours=10),
            end=now - timedelta(hours=2),
            quality=4,
            duration_minutes=480,
        )
    )
    test_session.commit()
    response = client.get("/stats/chart/image?days=7&lang=uk", headers=auth_headers)
    assert response.status_code == 200
    assert response.headers.get("content-type", "").startswith("image/png")
    assert response.content[:8] == b"\x89PNG\r\n\x1a\n"


def test_stats_chart_days_validation(client, auth_headers):
    """Test chart with invalid days parameter."""
    response = client.get("/stats/chart?days=0", headers=auth_headers)
    assert response.status_code == 422

    response = client.get("/stats/chart?days=31", headers=auth_headers)
    assert response.status_code == 422


def test_stats_unauthorized(client):
    """Test stats without authentication."""
    assert client.get("/stats/weekly").status_code == 401
    assert client.get("/stats/chart?days=7").status_code == 401

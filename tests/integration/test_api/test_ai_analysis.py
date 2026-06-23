"""Integration tests for /ai-analysis endpoints (FR-12)."""
import json
from datetime import date, datetime, timedelta
from unittest.mock import patch

from app.domain.models import SleepSession


def _add_recent_sessions(test_session, test_user, count: int):
    for i in range(count):
        day = date.today() - timedelta(days=count - i)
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


def test_patterns_insufficient_data(client, auth_headers):
    """Pattern analysis returns insufficient-data message with fewer than 3 sessions."""
    response = client.get("/ai-analysis/patterns", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["ai_status"] == "insufficient_data"
    assert "Not enough data" in body["insights"]


def test_patterns_success(client, auth_headers, test_user, test_session):
    """Pattern analysis returns structured result when enough sessions exist."""
    _add_recent_sessions(test_session, test_user, 5)
    ai_payload = json.dumps(
        {
            "summary": "Sleep is fairly consistent.",
            "patterns": ["Weekend sleep is longer"],
            "trends": "Stable",
            "insights": "Good routine overall.",
            "recommendations": ["Keep bedtime steady"],
        }
    )
    with patch(
        "app.services.pattern_analyzer.generate_sleep_advice_with_status"
    ) as mock_ai:
        mock_ai.return_value = {"text": ai_payload, "ai_status": "ok"}
        response = client.get("/ai-analysis/patterns?days=30", headers=auth_headers)

    assert response.status_code == 200
    body = response.json()
    assert body["total_sessions"] == 5
    assert body["patterns"] == ["Weekend sleep is longer"]
    assert body["ai_status"] == "ok"


def test_patterns_days_validation(client, auth_headers):
    """Days query parameter must stay within allowed bounds."""
    assert client.get("/ai-analysis/patterns?days=6", headers=auth_headers).status_code == 422
    assert client.get("/ai-analysis/patterns?days=91", headers=auth_headers).status_code == 422


def test_prediction_insufficient_data(client, auth_headers):
    """Prediction returns low confidence when fewer than 5 sessions exist."""
    response = client.get("/ai-analysis/prediction", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["prediction"] is None
    assert body["ai_status"] == "insufficient_data"


@patch("app.services.pattern_analyzer.generate_sleep_advice_with_status")
def test_prediction_success(
    mock_ai, client, auth_headers, test_user, test_session
):
    """Prediction returns forecast when enough sessions and AI responds."""
    _add_recent_sessions(test_session, test_user, 6)
    mock_ai.return_value = {
        "text": json.dumps(
            {
                "predicted_quality": 4,
                "predicted_hours": 7.5,
                "confidence": "high",
                "summary": "Likely a good night.",
                "reasoning": "Recent quality has been stable.",
                "recommendations": ["Avoid screens before bed"],
            }
        ),
        "ai_status": "ok",
    }
    response = client.get("/ai-analysis/prediction", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["prediction"]["quality"] == 4
    assert body["prediction"]["confidence"] == "high"
    assert body["ai_status"] == "ok"


def test_ai_analysis_unauthorized(client):
    """AI analysis endpoints require authentication."""
    assert client.get("/ai-analysis/patterns").status_code == 401
    assert client.get("/ai-analysis/prediction").status_code == 401

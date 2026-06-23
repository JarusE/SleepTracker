"""
Integration tests for goals API endpoints.
"""
import pytest
from unittest.mock import patch
from datetime import datetime, timedelta, date
from app.domain.models import SleepGoal, SleepSession


@pytest.fixture
def test_goal(test_session, test_user):
    """Create a test sleep goal."""
    goal = SleepGoal(
        user_id=test_user.id,
        min_hours=7.0,
        max_hours=8.0,
    )
    test_session.add(goal)
    test_session.commit()
    test_session.refresh(goal)
    return goal


@pytest.fixture
def recent_sleep_session(test_session, test_user):
    """Create a sleep session within the last 7 days (for evaluate/progress)."""
    today = date.today()
    start = datetime.combine(today - timedelta(days=1), datetime.min.time().replace(hour=22, minute=0))
    end = datetime.combine(today, datetime.min.time().replace(hour=7, minute=0))
    session = SleepSession(
        user_id=test_user.id,
        start=start,
        end=end,
        quality=4,
        duration_minutes=540,
    )
    test_session.add(session)
    test_session.commit()
    test_session.refresh(session)
    return session


def test_set_goal_success(client, auth_headers):
    """Test setting a sleep goal."""
    response = client.post(
        "/goals",
        json={"min_hours": 7.0, "max_hours": 8.5},
        headers=auth_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["min_hours"] == 7.0
    assert body["max_hours"] == 8.5
    assert "id" in body
    assert "created_at" in body


def test_set_goal_invalid_range(client, auth_headers):
    """Test setting goal where min > max."""
    response = client.post(
        "/goals",
        json={"min_hours": 9.0, "max_hours": 7.0},
        headers=auth_headers,
    )
    assert response.status_code == 400


def test_set_goal_replaces_previous(client, auth_headers, test_goal):
    """Test that new goal replaces the previous one."""
    response = client.post(
        "/goals",
        json={"min_hours": 6.0, "max_hours": 7.0},
        headers=auth_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["min_hours"] == 6.0
    assert body["max_hours"] == 7.0

    list_resp = client.get("/goals", headers=auth_headers)
    assert list_resp.status_code == 200
    goals = list_resp.json()
    assert len(goals) == 1
    assert goals[0]["min_hours"] == 6.0


def test_list_goals_empty(client, auth_headers):
    """Test listing goals when user has none."""
    response = client.get("/goals", headers=auth_headers)
    assert response.status_code == 200
    assert response.json() == []


def test_list_goals(client, auth_headers, test_goal):
    """Test listing user goals."""
    response = client.get("/goals", headers=auth_headers)
    assert response.status_code == 200
    goals = response.json()
    assert len(goals) >= 1
    assert goals[0]["min_hours"] == 7.0
    assert goals[0]["max_hours"] == 8.0


def test_get_current_goal_empty(client, auth_headers):
    """Test get current goal when none set."""
    response = client.get("/goals/current", headers=auth_headers)
    assert response.status_code == 200
    assert response.json() is None


def test_get_current_goal(client, auth_headers, test_goal):
    """Test get current goal."""
    response = client.get("/goals/current", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body is not None
    assert body["min_hours"] == 7.0
    assert body["max_hours"] == 8.0


def test_goals_unauthorized(client):
    """Test goals endpoints without auth."""
    assert client.get("/goals", headers={}).status_code == 401
    assert client.get("/goals/current", headers={}).status_code == 401
    assert client.post("/goals", json={"min_hours": 7, "max_hours": 8}).status_code == 401


@patch("app.routers.goals.generate_sleep_advice")
def test_evaluate_goal_success(mock_advice, client, auth_headers, test_goal, recent_sleep_session):
    """Test goal evaluation returns status and evaluation text."""
    mock_advice.return_value = "You are doing great."
    response = client.get("/goals/evaluate", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert "avg_hours" in body
    assert "goal_range" in body
    assert "status" in body
    assert body["status"] in ("below", "above", "within")
    assert "evaluation" in body


def test_evaluate_goal_no_goal(client, auth_headers):
    """Test evaluate when no goal set."""
    response = client.get("/goals/evaluate", headers=auth_headers)
    assert response.status_code == 404


def test_goal_progress(client, auth_headers, test_goal, recent_sleep_session):
    """Test goal progress endpoint."""
    response = client.get("/goals/progress", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert "goal_range" in body
    assert "target_hours" in body
    assert "avg_hours" in body
    assert "progress_pct" in body


def test_goal_progress_no_goal(client, auth_headers):
    """Test progress when no goal set."""
    response = client.get("/goals/progress", headers=auth_headers)
    assert response.status_code == 404


def test_sleep_streak(client, auth_headers, test_goal, recent_sleep_session):
    """Test sleep streak endpoint (uses sessions in chronological order)."""
    response = client.get("/goals/streak", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert "streak" in body
    assert isinstance(body["streak"], int)


def test_sleep_streak_no_goal(client, auth_headers):
    """Test streak when no goal set."""
    response = client.get("/goals/streak", headers=auth_headers)
    assert response.status_code == 404

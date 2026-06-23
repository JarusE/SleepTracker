"""
Unit tests for pattern analyzer service.
"""
import pytest
from datetime import datetime, date, timedelta
from sqlmodel import Session
from app.services.pattern_analyzer import analyze_sleep_patterns, predict_sleep_quality
from app.domain.models import SleepGoal, SleepSession, User

def test_analyze_patterns_insufficient_data(test_session, test_user):
    """Test pattern analysis with insufficient data."""
    # Create only 2 sessions (need at least 3)
    session1 = SleepSession(
        user_id=test_user.id,
        start=datetime(2025, 1, 1, 22, 0),
        end=datetime(2025, 1, 2, 7, 0),
        duration_minutes=540,
        quality=4
    )
    session2 = SleepSession(
        user_id=test_user.id,
        start=datetime(2025, 1, 2, 23, 0),
        end=datetime(2025, 1, 3, 8, 0),
        duration_minutes=540,
        quality=5
    )
    test_session.add(session1)
    test_session.add(session2)
    test_session.commit()
    
    result = analyze_sleep_patterns(test_session, test_user.id, days=30)
    
    assert "insights" in result
    assert "Not enough data" in result["insights"] or len(result.get("patterns", [])) == 0

def test_predict_sleep_quality_insufficient_data(test_session, test_user):
    """Test prediction with insufficient data."""
    # Create only 3 sessions (need at least 5)
    for i in range(3):
        session = SleepSession(
            user_id=test_user.id,
            start=datetime(2025, 1, i+1, 22, 0),
            end=datetime(2025, 1, i+2, 7, 0),
            duration_minutes=540,
            quality=4
        )
        test_session.add(session)
    test_session.commit()
    
    result = predict_sleep_quality(test_session, test_user.id, language="en")

    assert result.get("prediction") is None
    assert result.get("confidence") == "low"
    assert result.get("ai_status") == "insufficient_data"
    assert "Not enough" in result.get("message", "")

def test_analyze_patterns_success(test_session, test_user):
    """Test successful pattern analysis (sessions must fall within `days` window from today)."""
    # Create 7 sessions within the last 14 days so analyze_sleep_patterns(..., days=30) includes them
    for i in range(7):
        day = date.today() - timedelta(days=7 - i)
        start = datetime.combine(day, datetime.min.time()).replace(hour=22, minute=0)
        end = datetime.combine(day + timedelta(days=1), datetime.min.time()).replace(
            hour=7, minute=0
        )
        session = SleepSession(
            user_id=test_user.id,
            start=start,
            end=end,
            duration_minutes=540 + (i * 10),
            quality=4 if i % 2 == 0 else 5,
        )
        test_session.add(session)
    test_session.commit()

    result = analyze_sleep_patterns(test_session, test_user.id, days=30)

    assert "patterns" in result
    assert "trends" in result
    assert "insights" in result
    assert "recommendations" in result
    assert result["total_sessions"] == 7

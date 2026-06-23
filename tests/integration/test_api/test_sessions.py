"""
Integration tests for sessions API endpoints.
"""
import pytest
from datetime import datetime

def test_create_session_success(client, auth_headers):
    """Test creating a sleep session."""
    data = {
        "start": "2025-01-01T22:00:00",
        "end": "2025-01-02T07:00:00",
        "quality": 4,
        "notes": "Good sleep"
    }
    
    response = client.post("/sessions", json=data, headers=auth_headers)
    
    assert response.status_code == 201
    assert "session" in response.json()
    assert "feedback" in response.json()
    assert response.json()["session"]["quality"] == 4
    assert response.json()["session"]["duration_minutes"] == 540

def test_create_session_invalid_time(client, auth_headers):
    """Test creating session with invalid time range."""
    data = {
        "start": "2025-01-02T07:00:00",
        "end": "2025-01-01T22:00:00",  # End before start
        "quality": 4
    }
    
    response = client.post("/sessions", json=data, headers=auth_headers)
    
    assert response.status_code == 400

def test_create_session_duration_over_24h_allowed(client, auth_headers):
    """Long sleeps (>24h) are allowed after UI confirmation; backend accepts them."""
    data = {
        "start": "2025-01-01T00:00:00",
        "end": "2025-01-02T01:00:00",  # 25 hours
        "quality": 3
    }
    response = client.post("/sessions", json=data, headers=auth_headers)
    assert response.status_code == 201


def test_create_session_duration_over_72h_rejected(client, auth_headers):
    """Very long ranges remain invalid."""
    data = {
        "start": "2025-01-01T00:00:00",
        "end": "2025-01-04T01:00:00",  # 73 hours
        "quality": 3,
    }
    response = client.post("/sessions", json=data, headers=auth_headers)
    assert response.status_code == 400

def test_create_session_invalid_quality(client, auth_headers):
    """Test creating session with quality out of range 1-5."""
    data = {
        "start": "2025-01-01T22:00:00",
        "end": "2025-01-02T07:00:00",
        "quality": 10
    }
    response = client.post("/sessions", json=data, headers=auth_headers)
    assert response.status_code == 422

def test_list_sessions(client, auth_headers, test_sleep_session):
    """Test listing user sessions (paginated response)."""
    response = client.get("/sessions", headers=auth_headers)
    
    assert response.status_code == 200
    body = response.json()
    assert "items" in body
    assert "total" in body
    assert "page" in body
    assert "page_size" in body
    assert "pages" in body
    assert isinstance(body["items"], list)
    assert body["total"] >= 1
    assert len(body["items"]) >= 1

def test_list_sessions_pagination(client, auth_headers, test_sleep_session):
    """Test sessions list pagination."""
    response = client.get("/sessions?page=1&page_size=2", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["page"] == 1
    assert body["page_size"] == 2
    assert len(body["items"]) <= 2

def test_list_sessions_with_since_until(client, auth_headers, test_sleep_session):
    """Test listing sessions with date filters."""
    response = client.get(
        "/sessions",
        params={"since": "2025-01-01T00:00:00", "until": "2025-01-03T23:59:59"},
        headers=auth_headers
    )
    assert response.status_code == 200
    body = response.json()
    assert "items" in body
    assert body["total"] >= 1

def test_list_sessions_unauthorized(client):
    """Test listing sessions without authentication."""
    response = client.get("/sessions")
    
    assert response.status_code == 401

def test_create_session_unauthorized(client):
    """Test creating session without authentication."""
    data = {
        "start": "2025-01-01T22:00:00",
        "end": "2025-01-02T07:00:00"
    }
    
    response = client.post("/sessions", json=data)
    
    assert response.status_code == 401

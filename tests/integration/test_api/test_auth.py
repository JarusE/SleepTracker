"""
Integration tests for auth API endpoints.
"""
import pytest


def test_login_success(client, test_user):
    """Test login with valid credentials (form data)."""
    response = client.post(
        "/auth/token",
        data={"email": "test@example.com", "password": "testpassword123"},
    )
    assert response.status_code == 200
    body = response.json()
    assert "access_token" in body
    assert body["token_type"] == "bearer"
    assert len(body["access_token"]) > 0
    assert body["email"] == "test@example.com"
    assert "telegram_linked" in body
    assert "is_admin" in body


def test_login_wrong_password(client, test_user):
    """Test login with wrong password."""
    response = client.post(
        "/auth/token",
        data={"email": "test@example.com", "password": "wrongpassword"},
    )
    assert response.status_code == 401


def test_login_nonexistent_user(client):
    """Test login with non-existent email."""
    response = client.post(
        "/auth/token",
        data={"email": "nobody@example.com", "password": "somepass"},
    )
    assert response.status_code == 401


def test_login_unverified_user_allowed(client, test_session, test_user):
    """Login succeeds even when is_verified is False (legacy rows)."""
    test_user.is_verified = False
    test_session.add(test_user)
    test_session.commit()
    response = client.post(
        "/auth/token",
        data={"email": "test@example.com", "password": "testpassword123"},
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_register_success(client):
    """Test user registration."""
    response = client.post(
        "/auth/register",
        json={"email": "newuser@example.com", "password": "securepass123"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body.get("message") == "User created"


def test_register_duplicate_email(client, test_user):
    """Test registration with already registered email."""
    response = client.post(
        "/auth/register",
        json={"email": "test@example.com", "password": "otherpass123"},
    )
    assert response.status_code == 400

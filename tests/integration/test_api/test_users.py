"""
Integration tests for users API endpoints.
"""
import pytest


def test_get_me(client, auth_headers, test_user):
    """Test get current user profile."""
    response = client.get("/users/me", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == test_user.id
    assert body["email"] == test_user.email
    assert "is_admin" in body
    assert body.get("telegram_linked") is False


def test_get_me_unauthorized(client):
    """Test get me without token."""
    response = client.get("/users/me")
    assert response.status_code == 401


def test_check_user_exists(client, test_user, admin_headers):
    """Test check user endpoint when email exists (admin-only)."""
    response = client.get(
        "/users/check", params={"email": "test@example.com"}, headers=admin_headers
    )
    assert response.status_code == 200
    body = response.json()
    assert body["exists"] is True


def test_check_user_not_exists(client, admin_headers):
    """Test check user when email does not exist (admin-only)."""
    response = client.get(
        "/users/check",
        params={"email": "nonexistent@example.com"},
        headers=admin_headers,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["exists"] is False


def test_register_via_users_api(client):
    """Test user registration via /users POST (if used by frontend)."""
    response = client.post(
        "/users",
        json={"email": "new@example.com", "password": "password123"},
    )
    assert response.status_code == 201
    body = response.json()
    assert "id" in body
    assert body["email"] == "new@example.com"


def test_register_duplicate_email(client, test_user):
    """Test register with existing email."""
    response = client.post(
        "/users",
        json={"email": "test@example.com", "password": "password123"},
    )
    assert response.status_code == 400


def test_register_short_password(client):
    """Test register with password less than 8 characters (Pydantic validates first → 422)."""
    response = client.post(
        "/users",
        json={"email": "short@example.com", "password": "short"},
    )
    assert response.status_code == 422

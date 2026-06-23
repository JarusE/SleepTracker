"""Integration tests for admin and audit endpoints (FR-15, FR-16)."""
from app.core.auth import hash_password
from app.domain.models import User


def test_admin_overview_stats(client, admin_headers, test_user, test_sleep_session):
    """Admin can fetch aggregated overview statistics."""
    response = client.get("/admin/stats/overview", headers=admin_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total_users"] >= 1
    assert body["total_sessions"] >= 1
    assert "avg_sleep_hours" in body
    assert "avg_sleep_quality" in body


def test_admin_stats_forbidden_for_user(client, auth_headers):
    """Regular users cannot access admin statistics."""
    assert client.get("/admin/stats/overview", headers=auth_headers).status_code == 403
    assert client.get("/admin/stats/users", headers=auth_headers).status_code == 403
    assert client.get("/admin/stats/sessions", headers=auth_headers).status_code == 403


def test_admin_users_stats(client, admin_headers, test_user):
    """Admin users list includes registered users."""
    response = client.get("/admin/stats/users", headers=admin_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] >= 1
    assert len(body["items"]) >= 1
    emails = [item["email"] for item in body["items"]]
    assert test_user.email in emails


def test_admin_user_details(client, admin_headers, test_user, test_sleep_session):
    """Admin can fetch detailed profile for a specific user."""
    response = client.get(
        f"/admin/users/{test_user.id}/details", headers=admin_headers
    )
    assert response.status_code == 200
    body = response.json()
    assert body["user"]["email"] == test_user.email
    assert body["statistics"]["total_sessions"] >= 1
    assert len(body["recent_sessions"]) >= 1


def test_admin_user_details_not_found(client, admin_headers):
    """Unknown user id returns 404."""
    response = client.get("/admin/users/99999/details", headers=admin_headers)
    assert response.status_code == 404


def test_admin_toggle_admin_status(client, admin_headers, test_session):
    """Admin can toggle another user's admin flag and audit log is written."""
    other = User(
        email="toggle@example.com",
        hashed_password=hash_password("password12345"),
        is_verified=True,
        is_admin=False,
    )
    test_session.add(other)
    test_session.commit()
    test_session.refresh(other)

    response = client.post(
        f"/admin/users/{other.id}/toggle-admin", headers=admin_headers
    )
    assert response.status_code == 200
    assert response.json()["is_admin"] is True

    audit = client.get("/audit/logs?action=admin_toggled", headers=admin_headers)
    assert audit.status_code == 200
    assert audit.json()["total"] >= 1


def test_admin_cannot_toggle_self(client, admin_headers, test_admin_user):
    """Admin cannot change their own admin status."""
    response = client.post(
        f"/admin/users/{test_admin_user.id}/toggle-admin", headers=admin_headers
    )
    assert response.status_code == 400


def test_audit_logs_forbidden_for_user(client, auth_headers):
    """Audit logs are admin-only."""
    assert client.get("/audit/logs", headers=auth_headers).status_code == 403


def test_audit_logs_pagination(client, admin_headers):
    """Audit log endpoint returns paginated structure."""
    response = client.get("/audit/logs?page=1&page_size=10", headers=admin_headers)
    assert response.status_code == 200
    body = response.json()
    assert "items" in body
    assert body["page"] == 1
    assert body["page_size"] == 10

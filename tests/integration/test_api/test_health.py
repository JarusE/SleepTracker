"""Integration tests for health and monitoring endpoints (FR-17)."""


def test_health_ok(client):
    """Health endpoint reports service status."""
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True
    assert body["status"] in ("healthy", "degraded")
    assert "database" in body
    assert "cache" in body
    assert "ai_service" in body


def test_metrics_available_in_debug(client):
    """Metrics endpoint is open when DEBUG is enabled (test client default)."""
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "ai_service" in response.json()

from app.core.config import settings


def test_metrics_requires_token_in_production(client):
    old_debug = settings.DEBUG
    old_metrics_token = settings.METRICS_TOKEN
    settings.DEBUG = False
    settings.METRICS_TOKEN = "secret-token"
    try:
        forbidden = client.get("/metrics")
        assert forbidden.status_code == 403

        allowed = client.get("/metrics", headers={"X-Metrics-Token": "secret-token"})
        assert allowed.status_code == 200
        assert "ai_service" in allowed.json()
    finally:
        settings.DEBUG = old_debug
        settings.METRICS_TOKEN = old_metrics_token


def test_validation_error_body_hidden_in_production(client, auth_headers):
    old_debug = settings.DEBUG
    settings.DEBUG = False
    try:
        response = client.post(
            "/goals",
            json={"min_hours": "bad", "max_hours": 8},
            headers=auth_headers,
        )
        assert response.status_code == 422
        assert "detail" in response.json()
        assert "body" not in response.json()
    finally:
        settings.DEBUG = old_debug


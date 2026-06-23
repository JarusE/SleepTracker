"""Integration tests for /language endpoints (FR-14)."""


def test_available_languages(client):
    """Available languages are listed without authentication."""
    response = client.get("/language/available")
    assert response.status_code == 200
    body = response.json()
    codes = {lang["code"] for lang in body["languages"]}
    assert codes == {"uk", "en"}
    assert body["default"] == "uk"


def test_get_current_language(client, auth_headers, test_user):
    """Authenticated user receives stored language preference."""
    response = client.get("/language/current", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["language"] == test_user.language


def test_update_language_to_en(client, auth_headers):
    """User can switch language to English."""
    response = client.put(
        "/language/current", json={"language": "en"}, headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["language"] == "en"

    current = client.get("/language/current", headers=auth_headers)
    assert current.json()["language"] == "en"


def test_update_language_invalid(client, auth_headers):
    """Unsupported language code is rejected."""
    response = client.put(
        "/language/current", json={"language": "de"}, headers=auth_headers
    )
    assert response.status_code == 400


def test_get_translations(client, auth_headers):
    """Translations bundle is returned for requested language."""
    response = client.get("/language/translations?language=uk", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["language"] == "uk"
    assert isinstance(body["translations"], dict)
    assert len(body["translations"]) > 0


def test_language_endpoints_unauthorized(client):
    """Language preference endpoints require auth except /available."""
    assert client.get("/language/current").status_code == 401
    assert client.put("/language/current", json={"language": "en"}).status_code == 401

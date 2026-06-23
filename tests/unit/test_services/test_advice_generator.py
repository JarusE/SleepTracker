"""Unit tests for advice generator caching and fallback (FR-11)."""
from unittest.mock import patch

from app.services.advice_generator import generate_sleep_advice_with_status


@patch("app.services.advice_generator.cache")
@patch("app.services.advice_generator.init_vertex_client")
@patch("app.services.advice_generator.GenerativeModel")
def test_generate_advice_uses_cache(mock_model, mock_init, mock_cache):
    """Cached advice is returned without calling Vertex AI."""
    mock_cache.get.return_value = "Cached sleep tip."
    result = generate_sleep_advice_with_status(
        "Test prompt", cache_key="test-cache-key", use_cache=True
    )
    assert result["text"] == "Cached sleep tip."
    assert result["ai_status"] == "ok"
    mock_model.assert_not_called()


@patch("app.services.advice_generator.cache")
@patch("app.services.advice_generator.init_vertex_client")
def test_generate_advice_fallback_on_config_error(mock_init, mock_cache):
    """Missing model configuration returns localized fallback text."""
    mock_cache.get.return_value = None
    with patch("app.services.advice_generator.settings.GEMINI_MODEL", ""):
        result = generate_sleep_advice_with_status(
            "Test prompt", use_cache=False, language="uk"
        )
    assert result["ai_status"] == "fallback"
    assert len(result["text"]) > 0

"""Unit tests for input validation utilities."""
from datetime import datetime

import pytest

from app.utils.validation import (
    sanitize_email,
    sanitize_notes,
    sanitize_string,
    validate_quality,
    validate_time_range,
)


def test_validate_time_range_success():
    start = datetime(2025, 1, 1, 22, 0)
    end = datetime(2025, 1, 2, 7, 0)
    assert validate_time_range(start, end) == (start, end)


def test_validate_time_range_end_before_start():
    start = datetime(2025, 1, 2, 7, 0)
    end = datetime(2025, 1, 1, 22, 0)
    with pytest.raises(ValueError, match="after start"):
        validate_time_range(start, end)


def test_validate_time_range_too_long():
    start = datetime(2025, 1, 1, 22, 0)
    end = datetime(2025, 1, 5, 7, 0)
    with pytest.raises(ValueError, match="72"):
        validate_time_range(start, end)


def test_validate_time_range_too_short():
    start = datetime(2025, 1, 1, 22, 0)
    end = datetime(2025, 1, 1, 22, 15)
    with pytest.raises(ValueError, match="30 minutes"):
        validate_time_range(start, end)


def test_validate_quality_bounds():
    assert validate_quality(3) == 3
    assert validate_quality(None) is None
    with pytest.raises(ValueError):
        validate_quality(0)
    with pytest.raises(ValueError):
        validate_quality(6)


def test_sanitize_string_strips_html():
    assert sanitize_string("<b>hello</b> world") == "hello world"


def test_sanitize_notes_allows_safe_tags():
    result = sanitize_notes("<p>Good <strong>sleep</strong></p>")
    assert "Good" in result
    assert "<script>" not in (result or "")


def test_sanitize_email_normalizes():
    assert sanitize_email("User@Example.COM") == "user@example.com"


def test_sanitize_email_invalid():
    with pytest.raises(ValueError, match="Invalid email"):
        sanitize_email("not-an-email")

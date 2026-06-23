import re
from typing import Any, Optional
from pydantic import BaseModel
import bleach


def sanitize_string(value: str, max_length: Optional[int] = None) -> str:
    if not isinstance(value, str):
        return ""
    cleaned = bleach.clean(value, tags=[], strip=True)
    cleaned = re.sub("[\\x00-\\x1f\\x7f-\\x9f]", "", cleaned)
    cleaned = cleaned.strip()
    if max_length and len(cleaned) > max_length:
        cleaned = cleaned[:max_length]
    return cleaned


def sanitize_email(email: str) -> str:
    if not email:
        return ""
    email_pattern = "^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$"
    if not re.match(email_pattern, email):
        raise ValueError("Invalid email format")
    return email.lower().strip()


def sanitize_notes(notes: Optional[str]) -> Optional[str]:
    if not notes:
        return None
    allowed_tags = ["p", "br", "strong", "em", "u"]
    cleaned = bleach.clean(notes, tags=allowed_tags, attributes={}, strip=True)
    if len(cleaned) > 1000:
        cleaned = cleaned[:1000]
    return cleaned.strip() or None


def validate_time_range(start: Any, end: Any) -> tuple:
    from datetime import datetime

    if not isinstance(start, datetime) or not isinstance(end, datetime):
        raise ValueError("Start and end must be datetime objects")
    if end <= start:
        raise ValueError("End time must be after start time")
    duration = (end - start).total_seconds() / 3600
    max_sleep_hours = 72
    if duration > max_sleep_hours:
        raise ValueError(f"Sleep duration cannot exceed {max_sleep_hours} hours")
    if duration < 0.5:
        raise ValueError("Sleep duration must be at least 30 minutes")
    return (start, end)


def validate_quality(quality: Optional[int]) -> Optional[int]:
    if quality is None:
        return None
    if not isinstance(quality, int):
        raise ValueError("Quality must be an integer")
    if quality < 1 or quality > 5:
        raise ValueError("Quality must be between 1 and 5")
    return quality


class SanitizedBaseModel(BaseModel):

    class Config:
        validate_assignment = True
        extra = "forbid"

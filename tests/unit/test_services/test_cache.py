"""Unit tests for cache service in-memory fallback."""
import time

from app.services.cache import CacheService


def test_cache_set_and_get():
    service = CacheService()
    service.redis_client = None
    service.memory_cache = {}
    assert service.set("key1", {"value": 42}, ttl=60) is True
    assert service.get("key1") == {"value": 42}


def test_cache_expired_entry_returns_none():
    service = CacheService()
    service.redis_client = None
    service.memory_cache = {
        "expired": {"value": "old", "expires_at": time.time() - 1}
    }
    assert service.get("expired") is None


def test_cache_delete():
    service = CacheService()
    service.redis_client = None
    service.memory_cache = {"x": {"value": 1, "expires_at": time.time() + 60}}
    assert service.delete("x") is True
    assert service.get("x") is None


def test_cache_clear_pattern():
    service = CacheService()
    service.redis_client = None
    service.memory_cache = {
        "users:1": {"value": 1, "expires_at": time.time() + 60},
        "users:2": {"value": 2, "expires_at": time.time() + 60},
        "other": {"value": 3, "expires_at": time.time() + 60},
    }
    deleted = service.clear_pattern("users:*")
    assert deleted == 2
    assert service.get("other") == 3

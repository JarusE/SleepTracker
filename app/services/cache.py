import json
import logging
import time
from typing import Optional, Any
from app.core.config import settings

logger = logging.getLogger(__name__)
try:
    import redis

    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logger.warning("Redis not available. Install with: pip install redis")


class CacheService:

    def __init__(self):
        self.redis_client: Optional[redis.Redis] = None
        self.memory_cache: dict = {}
        _redis_socket_kw = {"socket_connect_timeout": 2, "socket_timeout": 2}
        if REDIS_AVAILABLE and settings.REDIS_URL:
            try:
                self.redis_client = redis.from_url(
                    settings.REDIS_URL, decode_responses=True, **_redis_socket_kw
                )
                self.redis_client.ping()
                logger.info("Redis cache initialized")
            except Exception as e:
                logger.warning(
                    f"Failed to connect to Redis: {e}. Using in-memory cache."
                )
                self.redis_client = None
        elif REDIS_AVAILABLE and settings.REDIS_HOST:
            try:
                self.redis_client = redis.Redis(
                    host=settings.REDIS_HOST,
                    port=settings.REDIS_PORT,
                    db=settings.REDIS_DB,
                    decode_responses=True,
                    **_redis_socket_kw,
                )
                self.redis_client.ping()
                logger.info("Redis cache initialized")
            except Exception as e:
                logger.warning(
                    f"Failed to connect to Redis: {e}. Using in-memory cache."
                )
                self.redis_client = None

    def get(self, key: str) -> Optional[Any]:
        try:
            if self.redis_client:
                value = self.redis_client.get(key)
                if value:
                    return json.loads(value)
            elif key in self.memory_cache:
                entry = self.memory_cache[key]
                if entry.get("expires_at") and entry["expires_at"] < time.time():
                    del self.memory_cache[key]
                    return None
                return entry.get("value")
        except Exception as e:
            logger.error(f"Cache get error: {e}", exc_info=True)
        return None

    def set(self, key: str, value: Any, ttl: int = 300) -> bool:
        try:
            if self.redis_client:
                self.redis_client.setex(key, ttl, json.dumps(value, default=str))
            else:
                self.memory_cache[key] = {
                    "value": value,
                    "expires_at": time.time() + ttl,
                }
                if len(self.memory_cache) > 1000:
                    current_time = time.time()
                    self.memory_cache = {
                        k: v
                        for k, v in self.memory_cache.items()
                        if v.get("expires_at", 0) > current_time
                    }
            return True
        except Exception as e:
            logger.error(f"Cache set error: {e}", exc_info=True)
            return False

    def delete(self, key: str) -> bool:
        try:
            if self.redis_client:
                self.redis_client.delete(key)
            else:
                self.memory_cache.pop(key, None)
            return True
        except Exception as e:
            logger.error(f"Cache delete error: {e}", exc_info=True)
            return False

    def clear_pattern(self, pattern: str) -> int:
        try:
            if self.redis_client:
                keys = self.redis_client.keys(pattern)
                if keys:
                    return self.redis_client.delete(*keys)
            else:
                import fnmatch

                deleted = 0
                for key in list(self.memory_cache.keys()):
                    if fnmatch.fnmatch(key, pattern):
                        del self.memory_cache[key]
                        deleted += 1
                return deleted
        except Exception as e:
            logger.error(f"Cache clear pattern error: {e}", exc_info=True)
        return 0


CHART_DAY_OPTIONS = (7, 14, 30)


def invalidate_user_chart_cache(user_id: int) -> None:
    for days in CHART_DAY_OPTIONS:
        cache.delete(f"sleep_chart:v4:{user_id}:{days}")


cache = CacheService()

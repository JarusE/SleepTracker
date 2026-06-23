import time
from collections import defaultdict
from typing import Dict, Tuple
from fastapi import Request, status
from fastapi.responses import JSONResponse
from app.core.config import settings
from app.services.cache import cache


class RateLimiter:

    def __init__(self):
        self.requests: Dict[str, list] = defaultdict(list)

    def is_allowed(
        self, key: str, max_requests: int, window_seconds: int
    ) -> Tuple[bool, int]:
        now = time.time()
        window_start = now - window_seconds
        self.requests[key] = [
            req_time for req_time in self.requests[key] if req_time > window_start
        ]
        if len(self.requests[key]) >= max_requests:
            return (False, 0)
        self.requests[key].append(now)
        remaining = max_requests - len(self.requests[key])
        return (True, remaining)


rate_limiter = RateLimiter()


def _parse_endpoint_limit(path: str) -> tuple[int, int]:
    if path.startswith("/auth") or path.startswith("/users/check"):
        return (15, 60)
    if path.startswith("/ai-analysis"):
        return (10, 60)
    if path.startswith("/admin"):
        return (60, 60)
    return (100, 60)


def _redis_is_allowed(
    key: str, max_requests: int, window_seconds: int
) -> tuple[bool, int]:
    redis_client = getattr(cache, "redis_client", None)
    if not redis_client:
        return rate_limiter.is_allowed(key, max_requests, window_seconds)
    count = redis_client.incr(key)
    if count == 1:
        redis_client.expire(key, window_seconds)
    if count > max_requests:
        return (False, 0)
    return (True, max_requests - count)


def get_client_identifier(request: Request) -> str:
    if hasattr(request.state, "user") and request.state.user:
        return f"user:{request.state.user.id}"
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        client_ip = forwarded.split(",")[0].strip()
    else:
        client_ip = request.client.host
    return f"ip:{client_ip}"


async def rate_limit_middleware(request: Request, call_next):
    if (
        settings.DEBUG
        or request.url.path in ("/health", "/telegram/webhook")
        or request.url.path.startswith("/internal/cron")
    ):
        return await call_next(request)
    max_requests, window = _parse_endpoint_limit(request.url.path)
    identifier = get_client_identifier(request)
    cache_key = (
        f"ratelimit:{identifier}:{request.url.path}:{int(time.time() // window)}"
    )
    allowed, remaining = _redis_is_allowed(cache_key, max_requests, window)
    if not allowed:
        return JSONResponse(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            content={"detail": "Rate limit exceeded", "retry_after": window},
            headers={
                "X-RateLimit-Limit": str(max_requests),
                "X-RateLimit-Remaining": "0",
                "Retry-After": str(window),
            },
        )
    response = await call_next(request)
    response.headers["X-RateLimit-Limit"] = str(max_requests)
    response.headers["X-RateLimit-Remaining"] = str(remaining)
    return response

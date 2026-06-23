import time
import logging
from fastapi import Request
from typing import Callable

logger = logging.getLogger(__name__)
SLOW_REQUEST_THRESHOLD = 1.0
VERY_SLOW_REQUEST_THRESHOLD = 3.0


async def performance_middleware(request: Request, call_next: Callable):
    start_time = time.time()
    response = await call_next(request)
    execution_time = time.time() - start_time
    if execution_time > VERY_SLOW_REQUEST_THRESHOLD:
        logger.warning(
            "Very slow request detected",
            extra={
                "path": request.url.path,
                "method": request.method,
                "execution_time_ms": execution_time * 1000,
                "status_code": response.status_code,
            },
        )
    elif execution_time > SLOW_REQUEST_THRESHOLD:
        logger.info(
            "Slow request",
            extra={
                "path": request.url.path,
                "method": request.method,
                "execution_time_ms": execution_time * 1000,
                "status_code": response.status_code,
            },
        )
    response.headers["X-Process-Time"] = f"{execution_time:.3f}"
    return response

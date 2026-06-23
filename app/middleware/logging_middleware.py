import time
import uuid
import logging
from fastapi import Request
from typing import Callable

logger = logging.getLogger(__name__)


async def logging_middleware(request: Request, call_next: Callable):
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id
    start_time = time.time()
    log_data = {
        "request_id": request_id,
        "method": request.method,
        "path": request.url.path,
        "query_params": dict(request.query_params),
        "client_ip": request.client.host if request.client else None,
    }
    if hasattr(request.state, "user") and request.state.user:
        log_data["user_id"] = request.state.user.id
        log_data["user_email"] = request.state.user.email
    logger.info("Request started %s %s", log_data["method"], log_data["path"])
    try:
        response = await call_next(request)
        execution_time = time.time() - start_time
        response_log = {
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "execution_time_ms": execution_time * 1000,
        }
        if hasattr(request.state, "user") and request.state.user:
            response_log["user_id"] = request.state.user.id
        logger.info(
            "Request completed %s %s -> %s",
            response_log["method"],
            response_log["path"],
            response_log["status_code"],
        )
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Execution-Time"] = f"{execution_time:.3f}"
        return response
    except Exception as e:
        execution_time = time.time() - start_time
        error_log = {
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "error": str(e),
            "error_type": type(e).__name__,
            "execution_time_ms": execution_time * 1000,
        }
        if hasattr(request.state, "user") and request.state.user:
            error_log["user_id"] = request.state.user.id
        logger.error("Request failed", extra=error_log, exc_info=True)
        raise

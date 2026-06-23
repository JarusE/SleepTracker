import logging
from typing import Any, Awaitable, Callable, Dict, Optional, Tuple
from aiogram import BaseMiddleware

logger = logging.getLogger(__name__)


def _extract_payload(event: Any) -> Optional[str]:
    direct_candidates: Tuple[str, ...] = ("text", "data", "caption")
    nested_candidates: Tuple[Tuple[str, str], ...] = (
        ("message", "text"),
        ("message", "caption"),
    )
    for attribute in direct_candidates:
        value = getattr(event, attribute, None)
        if value:
            return value
    for parent, child in nested_candidates:
        parent_obj = getattr(event, parent, None)
        if parent_obj:
            value = getattr(parent_obj, child, None)
            if value:
                return value
    return None


class TraceHandlerMiddleware(BaseMiddleware):

    async def __call__(
        self,
        handler: Callable[[Any, Dict[str, Any]], Awaitable[Any]],
        event: Any,
        data: Dict[str, Any],
    ) -> Any:
        handler_name = getattr(handler, "__name__", str(handler))
        handler_repr = repr(handler)
        event_type = type(event).__name__
        from_user = getattr(getattr(event, "from_user", None), "id", None)
        if from_user is None:
            message_user = getattr(getattr(event, "message", None), "from_user", None)
            from_user = getattr(message_user, "id", None)
        payload = _extract_payload(event)
        if payload:
            logger.debug(
                "trace event=%s user=%s handler=%s text=%r",
                event_type,
                from_user,
                handler_name,
                payload[:200] if len(payload) > 200 else payload,
            )
        return await handler(event, data)

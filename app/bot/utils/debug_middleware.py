import logging
from aiogram import BaseMiddleware
from typing import Callable, Awaitable, Dict, Any

logger = logging.getLogger(__name__)


class DebugMiddleware(BaseMiddleware):

    async def __call__(
        self,
        handler: Callable[[Any, Dict[str, Any]], Awaitable[Any]],
        event: Any,
        data: Dict[str, Any],
    ) -> Any:
        from_user = getattr(event.from_user, "id", None)
        text = getattr(event, "text", None)
        logger.debug(
            f"Middleware event: {type(event).__name__}, From user: {from_user}, Text: {text!r}"
        )
        return await handler(event, data)

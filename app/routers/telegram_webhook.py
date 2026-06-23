import asyncio
import logging
from aiogram.types import Update
from fastapi import APIRouter, HTTPException, Request
from app.bot.dispatcher_setup import create_bot, dp, setup_routers
from app.core.config import settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/telegram", tags=["telegram"])
_routers_ready = False
_bot = None


def _get_bot():
    global _bot, _routers_ready
    if _bot is None:
        _bot = create_bot()
    if not _routers_ready:
        setup_routers()
        _routers_ready = True
    return _bot


@router.get("/webhook")
async def telegram_webhook_get():
    return {"ok": True, "mode": "webhook"}


@router.post("/webhook")
async def telegram_webhook(request: Request):
    secret = (settings.TELEGRAM_WEBHOOK_SECRET or "").strip()
    if secret:
        header = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if header != secret:
            raise HTTPException(status_code=403, detail="Invalid webhook secret")
    try:
        payload = await request.json()
        update = Update.model_validate(payload, context={"bot": _get_bot()})
    except Exception as e:
        logger.warning("Invalid Telegram update payload: %s", e)
        raise HTTPException(status_code=400, detail="Invalid update") from e
    bot = _get_bot()
    await dp.feed_update(bot, update)
    return {"ok": True}


async def register_telegram_webhook() -> None:
    if not (settings.BOT_TOKEN or "").strip():
        logger.info("BOT_TOKEN not set — skipping Telegram webhook registration")
        return
    bot = _get_bot()
    webhook_url = f"{settings.BACKEND_URL.rstrip('/')}/telegram/webhook"
    secret = (settings.TELEGRAM_WEBHOOK_SECRET or "").strip() or None
    if not secret:
        logger.warning(
            "TELEGRAM_WEBHOOK_SECRET is not set; set it in Worker secrets for webhook auth"
        )
    try:
        await asyncio.wait_for(
            bot.set_webhook(
                url=webhook_url, secret_token=secret, drop_pending_updates=False
            ),
            timeout=15.0,
        )
    except asyncio.TimeoutError:
        logger.error("Telegram set_webhook timed out after 15s (url=%s)", webhook_url)
        return
    logger.info("Telegram webhook registered at %s", webhook_url)


async def shutdown_telegram_webhook() -> None:
    if _bot is None:
        return
    try:
        await _bot.session.close()
    except Exception as e:
        logger.warning("Error closing bot session: %s", e)

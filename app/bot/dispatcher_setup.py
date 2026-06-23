from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from app.bot.handlers import (
    admin,
    advice,
    auth,
    goals,
    language,
    reminders,
    sleep,
    stats,
)
from app.bot.utils import utils
from app.bot.utils.trace_middleware import TraceHandlerMiddleware
from app.core.config import settings

dp = Dispatcher()


def setup_routers() -> None:
    dp.message.middleware(TraceHandlerMiddleware())
    dp.callback_query.middleware(TraceHandlerMiddleware())
    dp.include_router(auth.router)
    dp.include_router(sleep.router)
    dp.include_router(reminders.router)
    dp.include_router(goals.router)
    dp.include_router(stats.router)
    dp.include_router(advice.router)
    dp.include_router(admin.router)
    dp.include_router(language.router)
    dp.include_router(utils.router)


def create_bot() -> Bot:
    token = (settings.BOT_TOKEN or "").strip()
    if not token:
        raise RuntimeError("BOT_TOKEN is not configured")
    return Bot(token=token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))

import asyncio
import logging
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from dotenv import load_dotenv

_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(_ROOT / ".env")
load_dotenv(_ROOT / ".env.local.docker", override=False)
from aiogram.utils.token import TokenValidationError, validate_token
from app.bot.dispatcher_setup import create_bot, setup_routers
from app.core.config import settings

logging.basicConfig(
    level=logging.DEBUG, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)


def _start_health_server(port: int) -> None:

    class _HealthHandler(BaseHTTPRequestHandler):

        def do_GET(self) -> None:
            if self.path in ("/", "/health"):
                self.send_response(200)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()
                self.wfile.write(b"ok")
            else:
                self.send_response(404)
                self.end_headers()

        def log_message(self, format: str, *args) -> None:
            pass

    httpd = HTTPServer(("0.0.0.0", port), _HealthHandler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    logger.info("Health server listening on 0.0.0.0:%s", port)


async def main():
    bot_token = (settings.BOT_TOKEN or "").strip()
    if not bot_token:
        logger.error("BOT_TOKEN is not set")
        sys.exit(1)
    try:
        validate_token(bot_token)
    except TokenValidationError:
        logger.error("BOT_TOKEN is invalid")
        sys.exit(1)
    health_port = os.getenv("BOT_HEALTH_PORT", "").strip()
    if health_port.isdigit():
        _start_health_server(int(health_port))
    bot = create_bot()
    setup_routers()
    logger.info("Starting Telegram polling (local/docker)")
    await bot.delete_webhook(drop_pending_updates=False)
    from app.bot.dispatcher_setup import dp

    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        sys.exit(0)

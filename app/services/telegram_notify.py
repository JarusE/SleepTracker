import logging
import requests
from app.core.config import settings

logger = logging.getLogger(__name__)


def notify_new_sleep_session(
    telegram_id: int, duration_minutes: int, language: str
) -> None:
    token = (settings.BOT_TOKEN or "").strip()
    if not token or not telegram_id:
        return
    hours = round(duration_minutes / 60, 1)
    if language == "en":
        text = f"Sleep session saved: {hours} h (from the website)."
    else:
        text = f"Сесію сну збережено: {hours} год (через сайт)."
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        r = requests.post(url, json={"chat_id": telegram_id, "text": text}, timeout=5)
        if r.status_code != 200:
            logger.debug("Telegram notify failed: %s %s", r.status_code, r.text[:200])
    except requests.RequestException as e:
        logger.debug("Telegram notify error: %s", e)

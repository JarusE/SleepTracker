import logging
from datetime import datetime, time, timezone
from zoneinfo import ZoneInfo
import requests
from sqlmodel import Session, select
from app.core.config import settings
from app.core.i18n import get_translation
from app.db import engine
from app.domain.models import SleepReminder, User

logger = logging.getLogger(__name__)
GRACE_MINUTES = 5


def _reminder_text(language: str | None) -> str:
    lang = language if language in ("uk", "en") else "uk"
    return get_translation("reminder_notify", lang)


def _send_telegram(telegram_id: int, text: str) -> bool:
    token = (settings.BOT_TOKEN or "").strip()
    if not token:
        logger.warning("BOT_TOKEN not set — cannot send reminder")
        return False
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        r = requests.post(url, json={"chat_id": telegram_id, "text": text}, timeout=10)
        if r.status_code != 200:
            logger.warning(
                "Telegram reminder failed chat_id=%s status=%s body=%s",
                telegram_id,
                r.status_code,
                r.text[:200],
            )
            return False
        return True
    except requests.RequestException as e:
        logger.warning("Telegram reminder error chat_id=%s: %s", telegram_id, e)
        return False


def _is_due(
    now_local: datetime, reminder_time: time, grace_minutes: int = GRACE_MINUTES
) -> bool:
    due = now_local.replace(
        hour=reminder_time.hour, minute=reminder_time.minute, second=0, microsecond=0
    )
    if now_local < due:
        return False
    elapsed_seconds = (now_local - due).total_seconds()
    return elapsed_seconds < grace_minutes * 60


def dispatch_due_reminders() -> dict[str, int]:
    now_utc = datetime.now(timezone.utc)
    checked = 0
    sent = 0
    skipped_no_telegram = 0
    skipped_not_due = 0
    skipped_already_sent = 0
    errors = 0
    with Session(engine) as session:
        reminders = session.exec(
            select(SleepReminder).where(SleepReminder.enabled == True)
        ).all()
        checked = len(reminders)
        for reminder in reminders:
            user = session.get(User, reminder.user_id)
            if not user or not user.telegram_id:
                skipped_no_telegram += 1
                continue
            try:
                tz = ZoneInfo(reminder.tz)
                now_local = now_utc.astimezone(tz)
                if not _is_due(now_local, reminder.time_local):
                    skipped_not_due += 1
                    continue
                today_local = now_local.date()
                if reminder.last_sent_date == today_local:
                    skipped_already_sent += 1
                    continue
                if _send_telegram(user.telegram_id, _reminder_text(user.language)):
                    reminder.last_sent_date = today_local
                    reminder.updated_at = datetime.utcnow()
                    session.add(reminder)
                    sent += 1
                    logger.info(
                        "Sleep reminder sent user_id=%s telegram_id=%s",
                        user.id,
                        user.telegram_id,
                    )
                else:
                    errors += 1
            except Exception as e:
                errors += 1
                logger.error(
                    "Error dispatching reminder id=%s user_id=%s: %s",
                    reminder.id,
                    reminder.user_id,
                    e,
                    exc_info=True,
                )
        session.commit()
    result = {
        "checked": checked,
        "sent": sent,
        "skipped": skipped_no_telegram + skipped_not_due + skipped_already_sent,
        "skipped_no_telegram": skipped_no_telegram,
        "skipped_not_due": skipped_not_due,
        "skipped_already_sent": skipped_already_sent,
        "errors": errors,
    }
    logger.info("Sleep reminders dispatch: %s", result)
    return result

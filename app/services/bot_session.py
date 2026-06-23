from datetime import datetime
from sqlmodel import Session, select
from app.core.auth import create_access_token
from app.domain.models import TelegramBotSession, User


def save_bot_session(session: Session, telegram_id: int, user_id: int) -> None:
    row = session.get(TelegramBotSession, telegram_id)
    if row:
        row.user_id = user_id
        row.updated_at = datetime.utcnow()
        session.add(row)
    else:
        session.add(TelegramBotSession(telegram_id=telegram_id, user_id=user_id))
    session.commit()


def clear_bot_session(session: Session, telegram_id: int) -> bool:
    row = session.get(TelegramBotSession, telegram_id)
    if not row:
        return False
    session.delete(row)
    session.commit()
    return True


def get_bot_access_token(session: Session, telegram_id: int) -> str | None:
    row = session.get(TelegramBotSession, telegram_id)
    if not row:
        return None
    user = session.get(User, row.user_id)
    if not user:
        return None
    return create_access_token({"sub": user.email})


def has_bot_session(session: Session, telegram_id: int) -> bool:
    return session.get(TelegramBotSession, telegram_id) is not None

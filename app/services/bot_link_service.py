import secrets
from datetime import datetime, timedelta
from fastapi import HTTPException
from sqlmodel import Session, select
from app.core.auth import create_access_token
from app.domain.models import BotLinkCode, User
from app.services.bot_session import save_bot_session

BOT_LINK_TTL_SECONDS = 600


class BotLinkError(Exception):

    def __init__(self, status: int, detail: str):
        self.status = status
        self.detail = detail
        super().__init__(detail)


def _purge_expired_bot_links(session: Session) -> None:
    now = datetime.utcnow()
    for row in session.exec(
        select(BotLinkCode).where(BotLinkCode.expires_at <= now)
    ).all():
        session.delete(row)


def create_link_code(session: Session, user_id: int) -> tuple[str, int]:
    _purge_expired_bot_links(session)
    for old in session.exec(
        select(BotLinkCode).where(BotLinkCode.user_id == user_id)
    ).all():
        session.delete(old)
    code = f"link_{secrets.token_hex(6)}"
    expires_at = datetime.utcnow() + timedelta(seconds=BOT_LINK_TTL_SECONDS)
    session.add(BotLinkCode(code=code, user_id=user_id, expires_at=expires_at))
    session.commit()
    return (code, BOT_LINK_TTL_SECONDS)


def consume_link_code(session: Session, code: str, telegram_user_id: int) -> str:
    code = code.strip()
    if not code.startswith("link_"):
        raise BotLinkError(404, "Invalid or expired code")
    now = datetime.utcnow()
    link_row = session.exec(select(BotLinkCode).where(BotLinkCode.code == code)).first()
    if not link_row or link_row.expires_at <= now:
        raise BotLinkError(404, "Invalid or expired code")
    user_id = link_row.user_id
    session.delete(link_row)
    for u in session.exec(
        select(User).where(User.telegram_id == telegram_user_id)
    ).all():
        u.telegram_id = None
        session.add(u)
    user = session.get(User, user_id)
    if not user:
        raise BotLinkError(404, "User not found")
    user.telegram_id = telegram_user_id
    session.add(user)
    session.commit()
    session.refresh(user)
    access_token = create_access_token({"sub": user.email})
    save_bot_session(session, telegram_user_id, user.id)
    return access_token


def consume_link_code_api(session: Session, code: str, telegram_user_id: int) -> str:
    try:
        return consume_link_code(session, code, telegram_user_id)
    except BotLinkError as e:
        raise HTTPException(status_code=e.status, detail=e.detail) from e

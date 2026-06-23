"""Tests for Telegram web pairing (one-time bot link codes)."""

from datetime import datetime, timedelta

from sqlmodel import select

from app.core.auth import create_access_token, hash_password
from app.domain.models import BotLinkCode, TelegramBotSession, User
from app.services.bot_session import clear_bot_session, get_bot_access_token
from app.services.bot_link_service import consume_link_code, create_link_code


def test_bot_link_create_requires_auth(client):
    r = client.post("/auth/bot-link")
    assert r.status_code == 401


def test_bot_link_create_and_consume(client, test_user, auth_headers, test_session):
    r = client.post("/auth/bot-link", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert body["code"].startswith("link_")
    assert body["expires_in"] == 600

    code = body["code"]
    r2 = client.post(
        "/auth/bot-link/consume",
        json={"code": code, "telegram_user_id": 42424242},
    )
    assert r2.status_code == 200
    assert "access_token" in r2.json()

    test_session.refresh(test_user)
    assert test_user.telegram_id == 42424242

    r3 = client.post(
        "/auth/bot-link/consume",
        json={"code": code, "telegram_user_id": 42424242},
    )
    assert r3.status_code == 404


def test_bot_link_consume_invalid_code(client):
    r = client.post(
        "/auth/bot-link/consume",
        json={"code": "link_deadbeefcafe", "telegram_user_id": 1},
    )
    assert r.status_code == 404


def test_bot_link_consume_expired_code(client, test_user, auth_headers, test_session):
    r = client.post("/auth/bot-link", headers=auth_headers)
    assert r.status_code == 200
    code = r.json()["code"]

    row = test_session.exec(select(BotLinkCode).where(BotLinkCode.code == code)).first()
    assert row is not None
    row.expires_at = datetime.utcnow() - timedelta(seconds=1)
    test_session.add(row)
    test_session.commit()

    r2 = client.post(
        "/auth/bot-link/consume",
        json={"code": code, "telegram_user_id": 99999},
    )
    assert r2.status_code == 404


def test_bot_link_reassigns_telegram_id(client, test_session):
    u1 = User(
        email="u1@example.com",
        hashed_password=hash_password("password12345"),
        is_verified=True,
        telegram_id=111,
    )
    u2 = User(
        email="u2@example.com",
        hashed_password=hash_password("password12345"),
        is_verified=True,
        telegram_id=None,
    )
    test_session.add(u1)
    test_session.add(u2)
    test_session.commit()
    test_session.refresh(u1)
    test_session.refresh(u2)

    token_u2 = create_access_token({"sub": u2.email})
    headers = {"Authorization": f"Bearer {token_u2}"}
    r = client.post("/auth/bot-link", headers=headers)
    assert r.status_code == 200
    code = r.json()["code"]

    r2 = client.post(
        "/auth/bot-link/consume",
        json={"code": code, "telegram_user_id": 111},
    )
    assert r2.status_code == 200

    test_session.refresh(u1)
    test_session.refresh(u2)
    assert u1.telegram_id is None
    assert u2.telegram_id == 111


def test_bot_session_survives_without_token_file(client, test_user, test_session):
    """Bot auth in DB allows re-login after logout without relying on local token files."""
    code, _ = create_link_code(test_session, test_user.id)
    tg_id = 555444333
    token1 = consume_link_code(test_session, code, tg_id)
    assert token1

    row = test_session.get(TelegramBotSession, tg_id)
    assert row is not None
    assert row.user_id == test_user.id

    assert clear_bot_session(test_session, tg_id)
    assert test_session.get(TelegramBotSession, tg_id) is None

    code2, _ = create_link_code(test_session, test_user.id)
    token2 = consume_link_code(test_session, code2, tg_id)
    assert token2
    assert get_bot_access_token(test_session, tg_id)

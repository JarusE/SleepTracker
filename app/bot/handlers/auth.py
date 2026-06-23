import asyncio
import logging
import os
from aiogram import Router, types, F
from aiogram.filters import Command, CommandObject, CommandStart
from sqlmodel import Session
from app.bot.ui.messages import esc
from app.bot.utils.utils import (
    token_path,
    make_main_menu,
    get_token,
    get_bot_lang,
    write_token_file,
    remove_token_file,
)
from app.db import engine
from app.services.bot_link_service import BotLinkError, consume_link_code
from app.services.bot_session import clear_bot_session

logger = logging.getLogger(__name__)
router = Router()


async def _get_lang_and_admin(uid: int):
    from app.bot.handlers.admin import check_admin

    token = get_token(uid)
    lang = await get_bot_lang(uid)
    is_admin = await check_admin(token) if token else False
    return (lang, is_admin)


@router.message(CommandStart())
async def cmd_start(message: types.Message, command: CommandObject):
    if command.args:
        handled = await _consume_bot_link_code(message, command.args.strip())
        if handled:
            return
    try:
        from app.core.i18n import get_translation

        lang, is_admin = await _get_lang_and_admin(message.from_user.id)
        t = lambda k: get_translation(k, lang)
        logged_in = bool(get_token(message.from_user.id))
        menu = make_main_menu(is_logged_in=logged_in, is_admin=is_admin, language=lang)
        text = f"<b>{esc(t('welcome'))}</b>"
        if not logged_in:
            text += f"\n\n{esc(t('welcome_onboarding'))}"
        await message.answer(text, reply_markup=menu)
    except Exception as e:
        logger.exception("Error in /start: %s", e)
        try:
            from app.core.i18n import get_translation

            await message.answer(
                f"<b>{esc(get_translation('welcome', 'uk'))}</b>",
                reply_markup=make_main_menu(is_logged_in=False, language="uk"),
            )
        except Exception:
            await message.answer("Ласкаво просимо до Sleep Tracker!")


@router.message(Command("link"))
async def cmd_link(message: types.Message):
    parts = (message.text or "").split(maxsplit=1)
    lang = await get_bot_lang(message.from_user.id)
    t = lambda k: get_translation(k, lang)
    if len(parts) < 2:
        await message.answer(t("bot_link_usage"))
        return
    await _consume_bot_link_code(message, parts[1])


@router.message(Command("anim"))
async def cmd_anim(message: types.Message, text: str = "Wait a little"):
    msg = await message.answer(text)
    dots = ["", ".", "..", "..."]
    i = 0
    last_text = None
    await asyncio.sleep(0.5)
    while i <= 4:
        current = f"{text}{dots[i % len(dots)]}"
        if current != last_text:
            try:
                await msg.edit_text(current)
                last_text = current
            except Exception as e:
                logger.warning("Animation error: %s", e, exc_info=True)
        i += 1
        await asyncio.sleep(0.6)
    return


async def _consume_bot_link_code(message: types.Message, code: str) -> bool:
    from app.core.i18n import get_translation

    code = code.strip()
    if not code.startswith("link_"):
        return False
    uid = message.from_user.id
    lang = await get_bot_lang(uid)
    t = lambda k: get_translation(k, lang)
    try:
        with Session(engine) as session:
            access_token = consume_link_code(session, code, uid)
    except BotLinkError as e:
        logger.warning(
            "bot-link consume failed telegram_id=%s code=%s status=%s detail=%s",
            uid,
            code[:20],
            e.status,
            e.detail,
        )
        if e.status == 404:
            await message.answer(t("bot_link_invalid"))
        else:
            await message.answer(t("something_wrong"))
        return True
    except Exception:
        logger.exception("bot-link consume error telegram_id=%s", uid)
        await message.answer(t("something_wrong"))
        return True
    write_token_file(uid, access_token)
    from app.bot.handlers.admin import check_admin

    is_admin = await check_admin(access_token)
    await message.answer(
        f"<b>{esc(t('login_success'))}</b>",
        reply_markup=make_main_menu(
            is_logged_in=True, is_admin=is_admin, language=lang
        ),
    )
    logger.info("bot login success telegram_id=%s", uid)
    return True


@router.callback_query(F.data == "login")
async def login_prompt(callback: types.CallbackQuery):
    from app.core.i18n import get_translation

    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    await callback.message.answer(t("login_via_website"))
    await callback.answer()


@router.callback_query(F.data == "logout")
async def handle_logout(callback: types.CallbackQuery):
    from app.core.i18n import get_translation

    uid = callback.from_user.id
    lang = await get_bot_lang(uid)
    t = lambda k: get_translation(k, lang)
    with Session(engine) as session:
        cleared_db = clear_bot_session(session, uid)
    cleared_file = remove_token_file(uid)
    if cleared_db or cleared_file:
        await callback.message.answer(
            f"<b>{esc(t('logout_success'))}</b>",
            reply_markup=make_main_menu(is_logged_in=False, language=lang),
        )
    else:
        await callback.message.answer(t("not_logged_in"))
    await callback.answer()

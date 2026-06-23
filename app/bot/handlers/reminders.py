import asyncio
import logging
import requests
from aiogram import Router, types, F
from aiogram.utils.keyboard import InlineKeyboardBuilder
from app.bot.ui.messages import esc, format_reminders_table
from app.bot.utils.utils import (
    get_token,
    get_bot_lang,
    safe_edit_or_send,
    make_main_menu,
    user_states,
)
from app.core.config import settings
from app.core.i18n import get_translation

logger = logging.getLogger(__name__)
router = Router()
BACKEND_URL = f"{settings.BACKEND_URL}/reminders"
_API_TIMEOUT = 30


def _awaiting_reminder_time(message: types.Message) -> bool:
    return (
        user_states.get(message.from_user.id, {}).get("state")
        == "awaiting_reminder_time"
    )


def _clear_reminder_state(uid: int) -> None:
    state = user_states.get(uid)
    if state and state.get("state") == "awaiting_reminder_time":
        user_states.pop(uid, None)


@router.callback_query(F.data == "reminders")
async def reminders_menu(callback: types.CallbackQuery):
    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    kb = InlineKeyboardBuilder()
    kb.button(text=t("reminder_add_btn"), callback_data="reminder_add")
    kb.button(text=t("reminder_list_btn"), callback_data="reminder_list")
    kb.button(text=t("back"), callback_data="back_main")
    kb.adjust(2, 1)
    await safe_edit_or_send(
        callback, f"<b>{esc(t('reminder_menu_title'))}</b>", reply_markup=kb.as_markup()
    )
    await callback.answer()


@router.callback_query(F.data == "reminder_add")
async def reminder_add(callback: types.CallbackQuery):
    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    user_states[callback.from_user.id] = {"state": "awaiting_reminder_time"}
    await callback.message.answer(t("choose_reminder_time"))
    await callback.answer()


@router.message(F.text.regexp("^(?:[01]\\d|2[0-3]):[0-5]\\d$"), _awaiting_reminder_time)
async def reminder_time_input(message: types.Message):
    uid = message.from_user.id
    lang = await get_bot_lang(uid)
    t = lambda k: get_translation(k, lang)
    token = get_token(uid)
    if not token:
        _clear_reminder_state(uid)
        return await message.answer(t("not_logged_in"))
    headers = {"Authorization": f"Bearer {token}"}
    data = {"time_local": message.text, "tz": "Europe/Kyiv", "enabled": True}
    try:
        r = await asyncio.to_thread(
            requests.post, BACKEND_URL, json=data, headers=headers, timeout=_API_TIMEOUT
        )
    except requests.RequestException as e:
        logger.warning("reminder create failed uid=%s: %s", uid, e)
        _clear_reminder_state(uid)
        return await message.answer(t("reminder_error"))
    _clear_reminder_state(uid)
    if r.status_code == 201:
        await message.answer(
            t("reminder_created"),
            reply_markup=make_main_menu(is_logged_in=True, language=lang),
        )
    else:
        logger.warning(
            "reminder create bad status uid=%s status=%s", uid, r.status_code
        )
        await message.answer(t("reminder_error"))


@router.callback_query(F.data == "reminder_list")
async def reminder_list(callback: types.CallbackQuery):
    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    token = get_token(callback.from_user.id)
    if not token:
        await callback.answer(t("not_logged_in"), show_alert=True)
        return
    headers = {"Authorization": f"Bearer {token}"}
    try:
        r = await asyncio.to_thread(
            requests.get, BACKEND_URL, headers=headers, timeout=_API_TIMEOUT
        )
    except requests.RequestException as e:
        logger.warning("reminder list failed uid=%s: %s", callback.from_user.id, e)
        await callback.message.answer(
            t("reminder_list_error"),
            reply_markup=make_main_menu(is_logged_in=True, language=lang),
        )
        await callback.answer()
        return
    if r.status_code != 200:
        logger.warning(
            "reminder list bad status uid=%s status=%s",
            callback.from_user.id,
            r.status_code,
        )
        await callback.message.answer(
            t("reminder_list_error"),
            reply_markup=make_main_menu(is_logged_in=True, language=lang),
        )
        await callback.answer()
        return
    reminders = r.json()
    text = format_reminders_table(reminders or [], t)
    await callback.message.answer(
        text, reply_markup=make_main_menu(is_logged_in=True, language=lang)
    )
    await callback.answer()

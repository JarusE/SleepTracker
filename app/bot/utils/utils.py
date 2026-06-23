import asyncio
import logging
import os
from calendar import monthrange
from datetime import datetime
from pathlib import Path
from aiogram import types, Router, F
from aiogram.utils.keyboard import InlineKeyboardBuilder
from app.bot.ui.messages import esc

logger = logging.getLogger(__name__)
TOKEN_DIR = Path(__file__).resolve().parent.parent / "tokens"
TOKEN_DIR.mkdir(exist_ok=True)
LOGIN_STATE = {}
user_states = {}


def token_path(uid: int) -> str:
    return f"{TOKEN_DIR}/token_{uid}.txt"


def write_token_file(uid: int, token: str) -> None:
    TOKEN_DIR.mkdir(parents=True, exist_ok=True)
    with open(token_path(uid), "w", encoding="utf-8") as f:
        f.write(token)


def remove_token_file(uid: int) -> bool:
    path = token_path(uid)
    if os.path.exists(path):
        os.remove(path)
        return True
    return False


def get_token(uid: int) -> str | None:
    try:
        from app.db import engine
        from sqlmodel import Session
        from app.services.bot_session import get_bot_access_token

        with Session(engine) as session:
            token = get_bot_access_token(session, uid)
            if token:
                return token
    except Exception as e:
        logger.warning("get_token from DB failed uid=%s: %s", uid, e)
    if os.path.exists(token_path(uid)):
        return open(token_path(uid), encoding="utf-8").read().strip()
    return None


def is_in_login_flow(uid: int) -> bool:
    return LOGIN_STATE.get(uid, {}).get("step") in ("email", "password", "register")


async def get_bot_lang(user_id: int) -> str:
    token = get_token(user_id)
    if token:
        from app.bot.utils.i18n_bot import get_user_language_from_api

        return await get_user_language_from_api(token)
    return "uk"


async def safe_edit_or_send(
    callback: types.CallbackQuery, text: str, reply_markup=None, **kwargs
):
    try:
        await callback.message.edit_text(text, reply_markup=reply_markup, **kwargs)
    except Exception:
        await callback.message.answer(text, reply_markup=reply_markup, **kwargs)


def make_main_menu(
    is_logged_in: bool = False, is_admin: bool = False, language: str = "uk"
):
    from app.core.i18n import get_translation

    t = lambda key: get_translation(key, language)
    kb = InlineKeyboardBuilder()
    if is_logged_in:
        kb.button(text=t("quick_last_night"), callback_data="quick_sleep_last_night")
    kb.button(text=t("add_sleep"), callback_data="add_sleep")
    kb.button(text=t("sessions"), callback_data="sessions")
    kb.button(text=t("stats"), callback_data="stats")
    if is_logged_in:
        kb.button(text=t("sessions_chart_btn"), callback_data="sessions_open_chart")
    kb.button(text=t("advice"), callback_data="advice")
    kb.button(text=t("patterns"), callback_data="patterns")
    kb.button(text=t("goals"), callback_data="goals")
    kb.button(text=t("reminders"), callback_data="reminders")
    if is_admin:
        kb.button(text=t("admin_panel"), callback_data="admin")
    kb.button(text=t("language"), callback_data="language")
    if is_logged_in:
        kb.button(text=t("logout"), callback_data="logout")
    else:
        kb.button(text=t("login"), callback_data="login")
    if is_logged_in and is_admin:
        kb.adjust(2, 2, 2, 2, 2, 2)
    elif is_logged_in:
        kb.adjust(2, 2, 2, 2, 3)
    else:
        kb.adjust(2, 2, 2, 2, 1)
    return kb.as_markup()


def make_goal_menu(language: str = "uk"):
    from app.core.i18n import get_translation

    t = lambda k: get_translation(k, language)
    kb = InlineKeyboardBuilder()
    kb.button(text=t("current_goal"), callback_data="goal_current")
    kb.button(text=t("set_goal"), callback_data="goal_set")
    kb.button(text=t("goal_progress"), callback_data="goal_progress")
    kb.button(text=t("back"), callback_data="back_from_goals")
    kb.adjust(2, 2)
    return kb.as_markup()


def make_confirm_goal_change_keyboard(language: str = "uk"):
    from app.core.i18n import get_translation

    t = lambda k: get_translation(k, language)
    kb = InlineKeyboardBuilder()
    kb.button(text=t("yes"), callback_data="goal_confirm_yes")
    kb.button(text=t("no"), callback_data="goal_confirm_no")
    kb.adjust(2)
    return kb.as_markup()


def make_calendar(
    prefix: str,
    year=None,
    month=None,
    include_back=False,
    back_action="back_main",
    language: str = "uk",
):
    from app.core.i18n import get_translation

    t = lambda k: get_translation(k, language)
    now = datetime.now()
    year = year or now.year
    month = month or now.month
    prev_month = month - 1 if month > 1 else 12
    next_month = month + 1 if month < 12 else 1
    prev_year = year if month > 1 else year - 1
    next_year = year if month < 12 else year + 1
    kb = InlineKeyboardBuilder()
    month_name = t(f"month_{month:02d}")
    kb.row(types.InlineKeyboardButton(text=f"{year}", callback_data="noop"))
    kb.row(
        types.InlineKeyboardButton(
            text=t("cal_prev"),
            callback_data=f"{prefix}_month:{prev_year}-{prev_month:02d}",
        ),
        types.InlineKeyboardButton(text=month_name, callback_data="noop"),
        types.InlineKeyboardButton(
            text=t("cal_next"),
            callback_data=f"{prefix}_month:{next_year}-{next_month:02d}",
        ),
    )
    week_header = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]
    kb.row(
        *[types.InlineKeyboardButton(text=d, callback_data="noop") for d in week_header]
    )
    days_in_month = monthrange(year, month)[1]
    first_weekday = datetime(year, month, 1).weekday()
    row_buf: list[types.InlineKeyboardButton] = []
    for _ in range((first_weekday + 1) % 7):
        row_buf.append(types.InlineKeyboardButton(text=" ", callback_data="ignore"))
    for day in range(1, days_in_month + 1):
        row_buf.append(
            types.InlineKeyboardButton(
                text=str(day), callback_data=f"{prefix}:{year}-{month:02d}-{day:02d}"
            )
        )
        if len(row_buf) == 7:
            kb.row(*row_buf)
            row_buf = []
    if row_buf:
        while len(row_buf) < 7:
            row_buf.append(types.InlineKeyboardButton(text=" ", callback_data="ignore"))
        kb.row(*row_buf)
    if include_back:
        from app.core.i18n import get_translation

        back_text = get_translation("back", language)
        kb.row(types.InlineKeyboardButton(text=back_text, callback_data=back_action))
    return kb.as_markup()


router = Router()


@router.callback_query(F.data == "back_main")
async def back_main(callback: types.CallbackQuery):
    from app.core.i18n import get_translation

    uid = callback.from_user.id
    lang = await get_bot_lang(uid)
    t = lambda k: get_translation(k, lang)
    logged_in = bool(get_token(uid))
    await safe_edit_or_send(
        callback,
        f"<b>{esc(t('main_menu'))}</b>",
        reply_markup=make_main_menu(is_logged_in=logged_in, language=lang),
    )
    await callback.answer()


@router.callback_query(F.data == "noop")
async def callback_noop(callback: types.CallbackQuery):
    await callback.answer()


@router.callback_query(F.data.startswith("sleep_start_date_month:"))
async def switch_month(callback: types.CallbackQuery):
    from app.bot.utils.i18n_bot import get_bot_lang
    from app.core.i18n import get_translation

    try:
        _, date_str = callback.data.split(":")
        year, month = map(int, date_str.split("-"))
    except Exception as e:
        logger.error(
            f"Error while parsing date: {e}",
            exc_info=True,
            extra={"callback_data": callback.data},
        )
        lang = await get_bot_lang(callback.from_user.id)
        return await callback.answer(get_translation("invalid_date", lang))
    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    await safe_edit_or_send(
        callback,
        t("choose_sleep_date"),
        reply_markup=make_calendar(
            "sleep_start_date", year=year, month=month, include_back=True, language=lang
        ),
    )
    await callback.answer()


async def animate_wait_message(
    message: types.Message, stop_event: asyncio.Event, text: str = "Wait a little"
):
    dots = ["", ".", "..", "..."]
    i = 0
    logger.debug("Animation started")
    await asyncio.sleep(0.4)
    while not stop_event.is_set():
        current = f"{text}{dots[i % len(dots)]}"
        try:
            await message.edit_text(current)
        except Exception as e:
            if "message is not modified" not in str(e):
                logger.warning(f"Animation error: {e}", exc_info=True)
        await asyncio.sleep(0.4)
        i += 1
    logger.debug("Animation stopped")


@router.callback_query(F.data.regexp("^back.*$"))
async def universal_back(callback: types.CallbackQuery):
    from app.core.i18n import get_translation

    uid = callback.from_user.id
    lang = await get_bot_lang(uid)
    t_main = get_translation("main_menu", lang)
    logged_in = bool(get_token(uid))
    try:
        await safe_edit_or_send(
            callback,
            f"<b>{esc(t_main)}</b>",
            reply_markup=make_main_menu(is_logged_in=logged_in, language=lang),
        )
    except Exception as e:
        logger.error(
            f"Error in universal_back: {e}",
            exc_info=True,
            extra={"user_id": callback.from_user.id},
        )
        try:
            await callback.message.answer(
                f"<b>{esc(get_translation('return_to_menu', lang))}</b>",
                reply_markup=make_main_menu(is_logged_in=True, language=lang),
            )
        except Exception as send_error:
            logger.error(
                f"Failed to send message in universal_back: {send_error}", exc_info=True
            )
    await callback.answer()


@router.callback_query(F.data.startswith("sleep_end_date_month:"))
async def switch_end_month(callback: types.CallbackQuery):
    from app.bot.utils.i18n_bot import get_bot_lang
    from app.core.i18n import get_translation

    try:
        _, date_str = callback.data.split(":")
        year, month = map(int, date_str.split("-"))
    except Exception as e:
        logger.error(
            f"Error while parsing end date: {e}",
            exc_info=True,
            extra={"callback_data": callback.data},
        )
        lang = await get_bot_lang(callback.from_user.id)
        return await callback.answer(get_translation("invalid_date", lang))
    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    await safe_edit_or_send(
        callback,
        t("choose_wake_date"),
        reply_markup=make_calendar(
            "sleep_end_date", year=year, month=month, include_back=True, language=lang
        ),
    )
    await callback.answer()

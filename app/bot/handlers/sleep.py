import asyncio
import logging
import re
from datetime import datetime, timedelta
import requests
from aiogram.filters import Command
from app.bot.handlers.admin import check_admin
from app.bot.ui.messages import (
    esc,
    format_sessions_page,
    format_sleep_saved_html,
    make_empty_sessions_markup,
    make_quality_rating_markup,
    make_sessions_list_markup,
)
from app.bot.handlers.stats import deliver_stats_chart
from app.bot.utils.utils import *
from app.core.config import settings
from app.core.i18n import get_translation

logger = logging.getLogger(__name__)
BACKEND_URL = settings.BACKEND_URL
router = Router()
SESSIONS_PAGE_SIZE = 6


@router.message(Command("sleep"))
async def cmd_sleep(message: types.Message):
    lang = await get_bot_lang(message.from_user.id)
    t = lambda k: get_translation(k, lang)
    await message.answer(
        t("choose_sleep_date"),
        reply_markup=make_calendar("sleep_start_date", language=lang),
    )


@router.callback_query(F.data == "quick_sleep_last_night")
async def quick_sleep_last_night(callback: types.CallbackQuery):
    token = get_token(callback.from_user.id)
    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    if not token:
        await callback.answer(t("not_logged_in"), show_alert=True)
        return
    today = datetime.now().date()
    yesterday = today - timedelta(days=1)
    user_states[callback.from_user.id] = {
        "start_date": yesterday.isoformat(),
        "start_time": "23:00",
        "end_date": today.isoformat(),
        "end_time": "07:00",
    }
    await callback.message.answer(
        t("quick_last_night_prompt"), reply_markup=make_quality_rating_markup(t)
    )
    await callback.answer()


@router.callback_query(F.data == "add_sleep")
async def add_sleep_start(callback: types.CallbackQuery):
    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    await safe_edit_or_send(
        callback,
        t("choose_sleep_date"),
        reply_markup=make_calendar("sleep_start_date", language=lang),
    )
    await callback.answer()


@router.callback_query(F.data == "sessions_open_chart")
async def sessions_open_chart(callback: types.CallbackQuery):
    await callback.answer()
    await deliver_stats_chart(
        callback.bot,
        callback.message.chat.id,
        callback.from_user.id,
        days=7,
        compact=True,
    )


@router.callback_query(F.data == "sessions")
async def list_sessions(callback: types.CallbackQuery):
    await _load_and_show_sessions(callback, page=0, show_loading=True)


@router.callback_query(F.data.startswith("sess_p:"))
async def sessions_page_nav(callback: types.CallbackQuery):
    try:
        page = int(callback.data.split(":")[1])
    except ValueError:
        page = 0
    await _load_and_show_sessions(callback, page=page, show_loading=False)


async def _load_and_show_sessions(
    callback: types.CallbackQuery, page: int, show_loading: bool
):
    token = get_token(callback.from_user.id)
    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    if not token:
        await callback.answer(t("not_logged_in"), show_alert=True)
        return
    headers = {"Authorization": f"Bearer {token}"}
    wait_msg = None
    animation_task = None
    stop_event = None
    if show_loading:
        wait_msg = await callback.message.answer(t("wait_loading"))
        stop_event = asyncio.Event()
        animation_task = asyncio.create_task(animate_wait_message(wait_msg, stop_event))
    try:
        response = await asyncio.to_thread(
            requests.get, f"{BACKEND_URL}/sessions", headers=headers, timeout=30
        )
    except requests.RequestException:
        if animation_task and stop_event and wait_msg:
            stop_event.set()
            await animation_task
            await wait_msg.edit_text(
                t("failed_fetch_sessions"),
                reply_markup=make_main_menu(is_logged_in=True, language=lang),
            )
        else:
            await callback.message.edit_text(
                t("failed_fetch_sessions"),
                reply_markup=make_main_menu(is_logged_in=True, language=lang),
            )
        await callback.answer()
        return
    if animation_task and stop_event:
        stop_event.set()
        await animation_task
    if response.status_code != 200:
        if wait_msg:
            await wait_msg.edit_text(
                t("failed_fetch_sessions"),
                reply_markup=make_main_menu(is_logged_in=True, language=lang),
            )
        else:
            await callback.message.edit_text(
                t("failed_fetch_sessions"),
                reply_markup=make_main_menu(is_logged_in=True, language=lang),
            )
        await callback.answer()
        return
    raw = response.json()
    if isinstance(raw, dict) and "items" in raw:
        sessions = raw["items"]
    elif isinstance(raw, list):
        sessions = raw
    else:
        sessions = []
    if not sessions:
        is_adm = await check_admin(token)
        empty_mk = make_empty_sessions_markup(lang, is_logged_in=True, is_admin=is_adm)
        if wait_msg:
            await wait_msg.edit_text(t("no_sessions"), reply_markup=empty_mk)
        else:
            await callback.message.edit_text(t("no_sessions"), reply_markup=empty_mk)
        await callback.answer()
        return
    html_text, pages = format_sessions_page(sessions, t, page, SESSIONS_PAGE_SIZE)
    page = max(0, min(page, pages - 1))
    mk = make_sessions_list_markup(page, pages, lang)
    if wait_msg:
        await wait_msg.edit_text(html_text, reply_markup=mk)
    else:
        await callback.message.edit_text(html_text, reply_markup=mk)
    await callback.answer()


@router.callback_query(F.data.startswith("sleep_start_date:"))
async def choose_sleep_start_date(callback: types.CallbackQuery):
    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    date = callback.data.split(":")[1]
    user_states[callback.from_user.id] = {"start_date": date}
    kb = InlineKeyboardBuilder()
    kb.button(text=t("back"), callback_data="back_to_start_date")
    await safe_edit_or_send(
        callback,
        t("enter_sleep_time_on_date").format(date=date),
        reply_markup=kb.as_markup(),
    )
    await callback.answer()


def _has_sleep_flow(message: types.Message) -> bool:
    return message.from_user.id in user_states


@router.message(F.text.regexp("^\\d{1,2}:\\d{2}$"), _has_sleep_flow)
async def handle_sleep_time_input(message: types.Message):
    if is_in_login_flow(message.from_user.id):
        return
    text = message.text.strip()
    if not re.match("^\\d{1,2}:\\d{2}$", text):
        return
    user_id = message.from_user.id
    user_data = user_states.get(user_id)
    if "start_date" in user_data and "start_time" not in user_data:
        from app.bot.utils.i18n_bot import get_bot_lang

        lang = await get_bot_lang(user_id)
        t = lambda k: get_translation(k, lang)
        user_data["start_time"] = text
        user_states[user_id] = user_data
        await message.answer(
            t("choose_wake_date_now"),
            reply_markup=make_calendar("sleep_end_date", language=lang),
        )
        return
    if "end_date" in user_data and "end_time" not in user_data:
        from app.bot.utils.i18n_bot import get_bot_lang

        lang = await get_bot_lang(user_id)
        t = lambda k: get_translation(k, lang)
        user_data["end_time"] = text
        user_states[user_id] = user_data
        await message.answer(
            t("rate_quality"), reply_markup=make_quality_rating_markup(t)
        )
        return
    logger.warning(f"Unhandled state for user {user_id}: {user_data}")


@router.callback_query(F.data.startswith("sleep_end_date:"))
async def choose_sleep_end_date(callback: types.CallbackQuery):
    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    date = callback.data.split(":")[1]
    user_data = user_states.get(callback.from_user.id, {})
    user_data["end_date"] = date
    user_states[callback.from_user.id] = user_data
    kb = InlineKeyboardBuilder()
    kb.button(text=t("back"), callback_data="back_to_end_date")
    await safe_edit_or_send(
        callback,
        t("enter_wake_time_on_date").format(date=date),
        reply_markup=kb.as_markup(),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("quality:"))
async def handle_quality_selection(callback: types.CallbackQuery):
    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    quality = int(callback.data.split(":")[1])
    user_data = user_states.get(callback.from_user.id, {})
    if not user_data or "end_date" not in user_data:
        await callback.answer(t("add_session_first"), show_alert=True)
        return
    user_data["quality"] = quality
    start = datetime.strptime(
        f"{user_data['start_date']} {user_data['start_time']}", "%Y-%m-%d %H:%M"
    ).isoformat()
    end = datetime.strptime(
        f"{user_data['end_date']} {user_data['end_time']}", "%Y-%m-%d %H:%M"
    ).isoformat()
    token = get_token(callback.from_user.id)
    if not token:
        return await callback.answer(t("not_logged_in"))
    headers = {"Authorization": f"Bearer {token}"}
    data = {"start": start, "end": end, "quality": quality}
    wait_msg = await callback.message.answer(t("wait_loading"))
    stop_event = asyncio.Event()
    animation_task = asyncio.create_task(animate_wait_message(wait_msg, stop_event))
    try:
        r = await asyncio.to_thread(
            requests.post, f"{BACKEND_URL}/sessions", json=data, headers=headers
        )
        stop_event.set()
        await animation_task
        logger.debug(
            f"Sent sleep session: user_id={callback.from_user.id}, response_status={r.status_code}"
        )
        if r.status_code == 201:
            feedback = None
            try:
                feedback = r.json().get("feedback")
            except Exception:
                pass
            msg = format_sleep_saved_html(quality, feedback, t)
            await wait_msg.edit_text(
                msg, reply_markup=make_main_menu(is_logged_in=True, language=lang)
            )
        else:
            await wait_msg.edit_text(
                t("sleep_failed"),
                reply_markup=make_main_menu(is_logged_in=True, language=lang),
            )
    except requests.RequestException:
        stop_event.set()
        await animation_task
        await wait_msg.edit_text(
            t("sleep_failed"),
            reply_markup=make_main_menu(is_logged_in=True, language=lang),
        )
    except Exception as e:
        stop_event.set()
        await animation_task
        await wait_msg.edit_text(
            f"{esc(t('something_wrong'))}: {esc(e)}",
            reply_markup=make_main_menu(is_logged_in=True, language=lang),
        )
    finally:
        user_states.pop(callback.from_user.id, None)
        await callback.answer()


@router.callback_query(F.data == "back_to_start_date")
async def back_to_start_date(callback: types.CallbackQuery):
    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    user_states.pop(callback.from_user.id, None)
    await callback.message.edit_text(
        t("choose_sleep_date"),
        reply_markup=make_calendar("sleep_start_date", language=lang),
    )
    await callback.answer()


@router.callback_query(F.data == "back_to_start_time")
async def back_to_start_time(callback: types.CallbackQuery):
    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    user_id = callback.from_user.id
    user_data = user_states.get(user_id, {})
    if "start_date" not in user_data:
        await callback.answer(t("no_start_date"), show_alert=True)
        return
    kb = InlineKeyboardBuilder()
    kb.button(text=t("back"), callback_data="back_to_start_date")
    await safe_edit_or_send(
        callback,
        t("enter_sleep_time_on_date").format(date=user_data["start_date"]),
        reply_markup=kb.as_markup(),
    )
    await callback.answer()


@router.callback_query(F.data == "back_to_end_date")
async def back_to_end_date(callback: types.CallbackQuery):
    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    user_id = callback.from_user.id
    user_data = user_states.get(user_id, {})
    await safe_edit_or_send(
        callback,
        t("choose_wake_date"),
        reply_markup=make_calendar("sleep_end_date", include_back=True, language=lang),
    )
    await callback.answer()

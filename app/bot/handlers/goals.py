import asyncio
import logging
import re
import requests
from app.bot.ui.messages import (
    esc,
    format_goal_current_html,
    format_goal_progress_html,
    split_telegram_html,
)
from app.bot.utils.utils import *
from app.core.config import settings
from app.core.i18n import get_translation

logger = logging.getLogger(__name__)
router = Router()
BACKEND_URL = settings.BACKEND_URL


def _awaiting_goal_input(message: types.Message) -> bool:
    return (
        user_states.get(message.from_user.id, {}).get("state") == "awaiting_goal_input"
    )


@router.callback_query(F.data == "goals")
async def goal_menu(callback: types.CallbackQuery):
    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    await safe_edit_or_send(
        callback,
        f"<b>{esc(t('goal_menu_title'))}</b>",
        reply_markup=make_goal_menu(language=lang),
    )
    await callback.answer()


@router.callback_query(F.data == "goal_current")
async def goal_current(callback: types.CallbackQuery):
    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    token = get_token(callback.from_user.id)
    if not token:
        return await callback.message.answer(t("not_logged_in"))
    headers = {"Authorization": f"Bearer {token}"}
    r = requests.get(f"{BACKEND_URL}/goals/current", headers=headers)
    if r.status_code == 200:
        data = r.json()
        text = format_goal_current_html(data if data else None, t)
        await callback.message.edit_text(
            text, reply_markup=make_goal_menu(language=lang)
        )
    else:
        await callback.message.edit_text(
            t("failed_get_goal"), reply_markup=make_goal_menu(language=lang)
        )
    await callback.answer()


@router.callback_query(F.data == "goal_set")
async def goal_set(callback: types.CallbackQuery):
    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    user_states[callback.from_user.id] = {"state": "awaiting_goal_input"}
    await safe_edit_or_send(callback, t("goal_set_prompt"))
    await callback.answer()


@router.message(F.text, ~F.text.startswith("/"), _awaiting_goal_input)
async def handle_goal_input(message: types.Message):
    uid = message.from_user.id
    lang = await get_bot_lang(uid)
    t = lambda k: get_translation(k, lang)
    text = message.text.strip()
    token = get_token(uid)
    if not token:
        return await message.answer(t("not_logged_in"))
    headers = {"Authorization": f"Bearer {token}"}
    try:
        hours = float(text)
        if 1 <= hours <= 24:
            user_states[uid] = {
                "state": "awaiting_goal_confirmation",
                "min_hours": hours,
                "max_hours": hours,
            }
            return await message.answer(
                t("goal_confirm_single").format(hours=hours),
                reply_markup=make_confirm_goal_change_keyboard(language=lang),
            )
    except:
        pass
    r = requests.post(
        f"{BACKEND_URL}/goals/parse-only", json={"text": text}, headers=headers
    )
    if r.status_code != 200:
        return await message.answer(t("failed_parse_goal"))
    data = r.json()
    min_h = data.get("min_hours")
    max_h = data.get("max_hours")
    user_states[uid] = {
        "state": "awaiting_goal_confirmation",
        "min_hours": min_h,
        "max_hours": max_h,
    }
    await message.answer(
        t("goal_set_confirm").format(min=min_h, max=max_h),
        reply_markup=make_confirm_goal_change_keyboard(language=lang),
    )


@router.callback_query(F.data == "goal_confirm_yes")
async def confirm_goal_yes(callback: types.CallbackQuery):
    uid = callback.from_user.id
    lang = await get_bot_lang(uid)
    t = lambda k: get_translation(k, lang)
    data = user_states.get(uid, {})
    min_h = data.get("min_hours")
    max_h = data.get("max_hours")
    if min_h is None or max_h is None:
        return await callback.message.answer(t("something_wrong"))
    token = get_token(uid)
    if not token:
        return await callback.message.answer(t("not_logged_in"))
    headers = {"Authorization": f"Bearer {token}"}
    r = requests.post(
        f"{BACKEND_URL}/goals",
        json={"min_hours": min_h, "max_hours": max_h},
        headers=headers,
    )
    if r.status_code not in (200, 201):
        return await callback.message.answer(
            t("failed_set_goal"), reply_markup=make_goal_menu(language=lang)
        )
    user_states[uid] = {}
    await safe_edit_or_send(
        callback, t("goal_set_success"), reply_markup=make_goal_menu(language=lang)
    )
    await callback.answer()


@router.callback_query(F.data == "goal_confirm_no")
async def confirm_goal_no(callback: types.CallbackQuery):
    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    user_states[callback.from_user.id] = {}
    await safe_edit_or_send(
        callback, t("goal_cancelled"), reply_markup=make_goal_menu(language=lang)
    )
    await callback.answer()


@router.callback_query(F.data == "goal_progress")
async def goal_progress(callback: types.CallbackQuery):
    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    token = get_token(callback.from_user.id)
    if not token:
        return await callback.message.answer(t("not_logged_in"))
    wait_msg = await callback.message.answer(t("wait_loading"))
    stop_event = asyncio.Event()
    animation_task = asyncio.create_task(animate_wait_message(wait_msg, stop_event))
    headers = {"Authorization": f"Bearer {token}"}
    try:
        r = await asyncio.to_thread(
            requests.get, f"{BACKEND_URL}/goals/evaluate", headers=headers
        )
    finally:
        stop_event.set()
        await animation_task
        try:
            await wait_msg.delete()
        except Exception as e:
            logger.warning(f"Failed to delete wait message: {e}", exc_info=True)
    if r.status_code == 200:
        data = r.json()
        msg = format_goal_progress_html(data, t)
        chunks = split_telegram_html(msg)
        for i, chunk in enumerate(chunks):
            await callback.message.answer(
                chunk,
                reply_markup=(
                    make_goal_menu(language=lang) if i == len(chunks) - 1 else None
                ),
            )
    else:
        await callback.message.answer(
            t("failed_evaluate_goal"), reply_markup=make_goal_menu(language=lang)
        )
    await callback.answer()


@router.callback_query(F.data == "back_from_goals")
async def back_from_goals(callback: types.CallbackQuery):
    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    await safe_edit_or_send(
        callback,
        f"<b>{esc(t('main_menu'))}</b>",
        reply_markup=make_main_menu(is_logged_in=True, language=lang),
    )
    await callback.answer()


@router.callback_query(F.data == "goal_streak")
async def goal_streak(callback: types.CallbackQuery):
    lang = await get_bot_lang(callback.from_user.id)
    t = lambda k: get_translation(k, lang)
    token = get_token(callback.from_user.id)
    if not token:
        return await callback.message.answer(t("not_logged_in"))
    headers = {"Authorization": f"Bearer {token}"}
    r = requests.get(f"{BACKEND_URL}/goals/streak", headers=headers)
    if r.status_code == 200:
        data = r.json()
        streak = data.get("streak", 0)
        msg = f"<b>{esc(t('goal_streak_msg').format(streak=streak))}</b>"
        await callback.message.edit_text(
            msg, reply_markup=make_goal_menu(language=lang)
        )
    else:
        await callback.message.edit_text(
            t("failed_evaluate_goal"), reply_markup=make_goal_menu(language=lang)
        )
    await callback.answer()

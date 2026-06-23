import asyncio
import logging
import requests
from aiogram.filters import Command
from app.bot.ui.messages import (
    format_advice_html,
    format_patterns_html,
    format_prediction_html,
    split_telegram_html,
)
from app.bot.utils.utils import *
from app.core.config import settings
from app.core.i18n import get_translation

logger = logging.getLogger(__name__)
router = Router()
BACKEND_URL = settings.BACKEND_URL


@router.callback_query(F.data == "advice")
async def show_advice(callback: types.CallbackQuery):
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
            requests.get, f"{BACKEND_URL}/advice", headers=headers, timeout=15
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
        advice_text = data.get("advice", t("no_advice"))
        avg = data.get("avg_hours")
        msg = format_advice_html(advice_text, avg, t)
        chunks = split_telegram_html(msg)
        for i, chunk in enumerate(chunks):
            await callback.message.answer(
                chunk,
                reply_markup=(
                    make_main_menu(is_logged_in=True, language=lang)
                    if i == len(chunks) - 1
                    else None
                ),
            )
    elif r.status_code == 404:
        await callback.message.answer(t("no_data_yet"))
    else:
        await callback.message.answer(t("failed_get_advice"))
    await callback.answer()


@router.message(Command("advice"))
async def cmd_advice(message: types.Message):
    lang = await get_bot_lang(message.from_user.id)
    t = lambda k: get_translation(k, lang)
    token = get_token(message.from_user.id)
    if not token:
        return await message.answer(t("not_logged_in"))
    wait_msg = await message.answer(t("wait_loading"))
    stop_event = asyncio.Event()
    animation_task = asyncio.create_task(animate_wait_message(wait_msg, stop_event))
    try:
        headers = {"Authorization": f"Bearer {token}"}
        r = requests.get(f"{BACKEND_URL}/advice", headers=headers, timeout=15)
        stop_event.set()
        await animation_task
        if r.status_code == 200:
            data = r.json()
            advice_text = data.get("advice", t("no_advice"))
            avg = data.get("avg_hours")
            msg = format_advice_html(advice_text, avg, t)
            chunks = split_telegram_html(msg)
            for i, chunk in enumerate(chunks):
                await message.answer(
                    chunk,
                    reply_markup=(
                        make_main_menu(is_logged_in=True, language=lang)
                        if i == len(chunks) - 1
                        else None
                    ),
                )
        elif r.status_code == 404:
            await message.answer(t("no_data_yet"))
        else:
            await message.answer(t("failed_get_advice"))
    except requests.RequestException:
        stop_event.set()
        await animation_task
        await message.answer(t("failed_get_advice"))
    except Exception as e:
        stop_event.set()
        await animation_task
        await message.answer(f"{t('something_wrong')}: {e}")


@router.message(Command("patterns"))
@router.callback_query(F.data == "patterns")
async def show_patterns(callback_or_message):
    if isinstance(callback_or_message, types.CallbackQuery):
        callback = callback_or_message
        message = callback.message
        user_id = callback.from_user.id
    else:
        message = callback_or_message
        user_id = message.from_user.id
        callback = None
    lang = await get_bot_lang(user_id)
    t = lambda k: get_translation(k, lang)
    token = get_token(user_id)
    if not token:
        return await message.answer(t("not_logged_in"))
    wait_msg = await message.answer(t("analyzing"))
    stop_event = asyncio.Event()
    animation_task = asyncio.create_task(animate_wait_message(wait_msg, stop_event))
    try:
        headers = {"Authorization": f"Bearer {token}"}
        r = await asyncio.to_thread(
            requests.get,
            f"{BACKEND_URL}/ai-analysis/patterns?days=30",
            headers=headers,
            timeout=30,
        )
        stop_event.set()
        await animation_task
        try:
            await wait_msg.delete()
        except Exception:
            pass
        if r.status_code == 200:
            data = r.json()
            msg = format_patterns_html(data, t)
            chunks = split_telegram_html(msg)
            for i, chunk in enumerate(chunks):
                await message.answer(
                    chunk,
                    reply_markup=(
                        make_main_menu(is_logged_in=True, language=lang)
                        if i == len(chunks) - 1
                        else None
                    ),
                )
        else:
            await message.answer(t("failed_analyze"))
    except Exception as e:
        stop_event.set()
        await animation_task
        logger.error(f"Error in patterns analysis: {e}", exc_info=True)
        await message.answer(t("failed_analyze"))
    if callback:
        await callback.answer()


@router.message(Command("predict"))
async def cmd_predict(message: types.Message):
    lang = await get_bot_lang(message.from_user.id)
    t = lambda k: get_translation(k, lang)
    token = get_token(message.from_user.id)
    if not token:
        return await message.answer(t("not_logged_in"))
    wait_msg = await message.answer(t("analyzing"))
    stop_event = asyncio.Event()
    animation_task = asyncio.create_task(animate_wait_message(wait_msg, stop_event))
    try:
        headers = {"Authorization": f"Bearer {token}"}
        r = await asyncio.to_thread(
            requests.get,
            f"{BACKEND_URL}/ai-analysis/prediction",
            headers=headers,
            timeout=30,
        )
        stop_event.set()
        await animation_task
        try:
            await wait_msg.delete()
        except Exception:
            pass
        if r.status_code == 200:
            data = r.json()
            msg = format_prediction_html(data, t)
            chunks = split_telegram_html(msg)
            for i, chunk in enumerate(chunks):
                await message.answer(
                    chunk,
                    reply_markup=(
                        make_main_menu(is_logged_in=True, language=lang)
                        if i == len(chunks) - 1
                        else None
                    ),
                )
        else:
            await message.answer(t("failed_prediction"))
    except Exception as e:
        stop_event.set()
        await animation_task
        logger.error(f"Error in prediction: {e}", exc_info=True)
        await message.answer(t("failed_prediction"))

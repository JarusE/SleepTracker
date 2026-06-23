import logging
import requests
from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from app.bot.utils.utils import (
    get_token,
    get_bot_lang,
    make_main_menu,
    animate_wait_message,
)
from app.core.config import settings
import asyncio

logger = logging.getLogger(__name__)
router = Router()
BACKEND_URL = settings.BACKEND_URL


def make_admin_menu(language: str = "uk"):
    from app.core.i18n import get_translation

    t = lambda k: get_translation(k, language)
    kb = InlineKeyboardBuilder()
    kb.button(text=t("overview_stats"), callback_data="admin_overview")
    kb.button(text=t("users_stats"), callback_data="admin_users")
    kb.button(text=t("sessions_stats"), callback_data="admin_sessions")
    kb.button(text=t("activity_stats"), callback_data="admin_activity")
    kb.button(text=t("admin_main_menu"), callback_data="back_main")
    kb.adjust(2, 2, 1)
    return kb.as_markup()


async def check_admin(token: str) -> bool:
    try:
        headers = {"Authorization": f"Bearer {token}"}
        r = await asyncio.to_thread(
            requests.get,
            f"{BACKEND_URL}/admin/stats/overview",
            headers=headers,
            timeout=5,
        )
        return r.status_code == 200
    except Exception as e:
        logger.error(f"Error checking admin status: {e}", exc_info=True)
    return False


@router.message(Command("admin"))
@router.callback_query(F.data == "admin")
async def admin_panel(callback_or_message):
    if isinstance(callback_or_message, types.CallbackQuery):
        callback = callback_or_message
        message = callback.message
        user_id = callback.from_user.id
    else:
        message = callback_or_message
        user_id = message.from_user.id
        callback = None
    from app.core.i18n import get_translation

    lang = await get_bot_lang(user_id)
    t = lambda k: get_translation(k, lang)
    token = get_token(user_id)
    if not token:
        msg = t("not_logged_in")
        if callback:
            await callback.message.answer(msg)
            await callback.answer()
        else:
            await message.answer(msg)
        return
    is_admin = await check_admin(token)
    if not is_admin:
        msg = t("admin_access_denied")
        if callback:
            await callback.message.answer(
                msg, reply_markup=make_main_menu(is_logged_in=True, language=lang)
            )
            await callback.answer()
        else:
            await message.answer(
                msg, reply_markup=make_main_menu(is_logged_in=True, language=lang)
            )
        return
    msg = f"{t('admin_panel_title')}\n\n{t('admin_select_option')}"
    if callback:
        await callback.message.edit_text(
            msg, reply_markup=make_admin_menu(language=lang)
        )
        await callback.answer()
    else:
        await message.answer(msg, reply_markup=make_admin_menu(language=lang))


@router.callback_query(F.data == "admin_overview")
async def admin_overview(callback: types.CallbackQuery):
    lang = await get_bot_lang(callback.from_user.id)
    from app.core.i18n import get_translation

    t = lambda k: get_translation(k, lang)
    token = get_token(callback.from_user.id)
    if not token:
        return await callback.message.answer(t("not_logged_in"))
    wait_msg = await callback.message.answer(t("wait_loading"))
    stop_event = asyncio.Event()
    animation_task = asyncio.create_task(animate_wait_message(wait_msg, stop_event))
    try:
        headers = {"Authorization": f"Bearer {token}"}
        r = await asyncio.to_thread(
            requests.get,
            f"{BACKEND_URL}/admin/stats/overview",
            headers=headers,
            timeout=15,
        )
        stop_event.set()
        await animation_task
        try:
            await wait_msg.delete()
        except Exception:
            pass
        if r.status_code == 200:
            data = r.json()
            msg = f"{t('overview_stats')}\n\n"
            msg += f"{t('total_users')}: {data.get('total_users', 0)}\n"
            msg += f"{t('active_users')}: {data.get('active_users', 0)}\n"
            msg += f"{t('total_sessions')}: {data.get('total_sessions', 0)}\n"
            msg += f"Goals: {data.get('total_goals', 0)}\n"
            msg += f"Reminders: {data.get('total_reminders', 0)}\n"
            msg += f"Avg sleep: {data.get('avg_sleep_hours', 0)}h\n"
            msg += f"Avg quality: {data.get('avg_sleep_quality', 0)}/5"
            kb = InlineKeyboardBuilder()
            kb.button(text=t("back"), callback_data="admin")
            await callback.message.answer(msg, reply_markup=kb.as_markup())
        else:
            await callback.message.answer(t("failed_get_stats"))
    except Exception as e:
        stop_event.set()
        await animation_task
        logger.error(f"Error in admin overview: {e}", exc_info=True)
        await callback.message.answer(t("failed_get_stats"))
    await callback.answer()


@router.callback_query(F.data == "admin_users")
async def admin_users(callback: types.CallbackQuery):
    lang = await get_bot_lang(callback.from_user.id)
    from app.core.i18n import get_translation

    t = lambda k: get_translation(k, lang)
    token = get_token(callback.from_user.id)
    if not token:
        return await callback.message.answer(t("not_logged_in"))
    wait_msg = await callback.message.answer(t("wait_loading"))
    stop_event = asyncio.Event()
    animation_task = asyncio.create_task(animate_wait_message(wait_msg, stop_event))
    try:
        headers = {"Authorization": f"Bearer {token}"}
        r = await asyncio.to_thread(
            requests.get,
            f"{BACKEND_URL}/admin/stats/users?limit=10",
            headers=headers,
            timeout=15,
        )
        stop_event.set()
        await animation_task
        try:
            await wait_msg.delete()
        except Exception:
            pass
        if r.status_code == 200:
            data = r.json()
            users = (
                data.get("items", [])
                if isinstance(data, dict)
                else data if isinstance(data, list) else []
            )
            if not users:
                msg = t("no_data")
            else:
                msg = f"{t('users_stats')}\n\n"
                for user in users[:10] if isinstance(users, list) else []:
                    msg += f"{user.get('email', 'N/A')}\n"
                    msg += (
                        f"   {t('total_sessions')}: {user.get('total_sessions', 0)}\n"
                    )
                    msg += f"   Avg: {user.get('avg_sleep_hours', 0)}h\n"
                    if user.get("last_session"):
                        msg += f"   Last: {str(user.get('last_session', ''))[:10]}\n"
                    msg += "\n"
            kb = InlineKeyboardBuilder()
            kb.button(text=t("back"), callback_data="admin")
            await callback.message.answer(msg[:4000], reply_markup=kb.as_markup())
        else:
            await callback.message.answer(t("failed_get_stats"))
    except Exception as e:
        stop_event.set()
        await animation_task
        logger.error(f"Error in admin users: {e}", exc_info=True)
        await callback.message.answer(t("failed_get_stats"))
    await callback.answer()


@router.callback_query(F.data == "admin_sessions")
async def admin_sessions(callback: types.CallbackQuery):
    lang = await get_bot_lang(callback.from_user.id)
    from app.core.i18n import get_translation

    t = lambda k: get_translation(k, lang)
    token = get_token(callback.from_user.id)
    if not token:
        return await callback.message.answer(t("not_logged_in"))
    wait_msg = await callback.message.answer(t("wait_loading"))
    stop_event = asyncio.Event()
    animation_task = asyncio.create_task(animate_wait_message(wait_msg, stop_event))
    try:
        headers = {"Authorization": f"Bearer {token}"}
        r = await asyncio.to_thread(
            requests.get,
            f"{BACKEND_URL}/admin/stats/sessions?days=7",
            headers=headers,
            timeout=15,
        )
        stop_event.set()
        await animation_task
        try:
            await wait_msg.delete()
        except Exception:
            pass
        if r.status_code == 200:
            stats = r.json()
            if not stats:
                msg = t("no_data")
            else:
                msg = f"{t('sessions_stats')}\n\n"
                for stat in stats[-7:] if isinstance(stats, list) else []:
                    msg += f"{stat.get('date', 'N/A')}\n"
                    msg += (
                        f"   {t('total_sessions')}: {stat.get('sessions_count', 0)}\n"
                    )
                    msg += f"   Avg: {stat.get('avg_hours', 0)}h\n"
                    if stat.get("avg_quality"):
                        msg += f"   {t('quality')}: {stat.get('avg_quality', 0)}/5\n"
                    msg += "\n"
            kb = InlineKeyboardBuilder()
            kb.button(text=t("back"), callback_data="admin")
            await callback.message.answer(msg[:4000], reply_markup=kb.as_markup())
        else:
            await callback.message.answer(t("failed_get_stats"))
    except Exception as e:
        stop_event.set()
        await animation_task
        logger.error(f"Error in admin sessions: {e}", exc_info=True)
        await callback.message.answer(t("failed_get_stats"))
    await callback.answer()


@router.callback_query(F.data == "admin_activity")
async def admin_activity(callback: types.CallbackQuery):
    lang = await get_bot_lang(callback.from_user.id)
    from app.core.i18n import get_translation

    t = lambda k: get_translation(k, lang)
    token = get_token(callback.from_user.id)
    if not token:
        return await callback.message.answer(t("not_logged_in"))
    wait_msg = await callback.message.answer(t("wait_loading"))
    stop_event = asyncio.Event()
    animation_task = asyncio.create_task(animate_wait_message(wait_msg, stop_event))
    try:
        headers = {"Authorization": f"Bearer {token}"}
        r = await asyncio.to_thread(
            requests.get,
            f"{BACKEND_URL}/admin/stats/activity?days=7",
            headers=headers,
            timeout=15,
        )
        stop_event.set()
        await animation_task
        try:
            await wait_msg.delete()
        except Exception:
            pass
        if r.status_code == 200:
            data = r.json()
            msg = f"{t('activity_stats')}\n\n"
            if data.get("new_users"):
                msg += f"{t('total_users')}:\n"
                for item in data.get("new_users", [])[-7:]:
                    msg += f"   {item.get('date', 'N/A')}: {item.get('count', 0)}\n"
                msg += "\n"
            if data.get("sessions"):
                msg += f"{t('total_sessions')}:\n"
                for item in data.get("sessions", [])[-7:]:
                    msg += f"   {item.get('date', 'N/A')}: {item.get('count', 0)} ({item.get('active_users', 0)} {t('active_users')})\n"
            kb = InlineKeyboardBuilder()
            kb.button(text=t("back"), callback_data="admin")
            await callback.message.answer(msg[:4000], reply_markup=kb.as_markup())
        else:
            await callback.message.answer(t("failed_get_stats"))
    except Exception as e:
        stop_event.set()
        await animation_task
        logger.error(f"Error in admin activity: {e}", exc_info=True)
        await callback.message.answer(t("failed_get_stats"))
    await callback.answer()

import logging
import requests
import asyncio
from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from app.bot.utils.utils import get_token, make_main_menu
from app.bot.utils.i18n_bot import get_user_language_from_api, t, make_language_menu
from app.core.config import settings

logger = logging.getLogger(__name__)
router = Router()
BACKEND_URL = settings.BACKEND_URL


@router.message(Command("language"))
@router.callback_query(F.data == "language")
async def language_menu(callback_or_message):
    if isinstance(callback_or_message, types.CallbackQuery):
        callback = callback_or_message
        message = callback.message
        user_id = callback.from_user.id
    else:
        message = callback_or_message
        user_id = message.from_user.id
        callback = None
    token = get_token(user_id)
    if not token:
        lang = "uk"
    else:
        lang = await get_user_language_from_api(token)
    msg = t("change_language", lang)
    if callback:
        await callback.message.edit_text(
            msg, reply_markup=make_language_menu(language=lang)
        )
        await callback.answer()
    else:
        await message.answer(msg, reply_markup=make_language_menu(language=lang))


@router.callback_query(F.data.startswith("lang_"))
async def change_language(callback: types.CallbackQuery):
    lang_code = callback.data.split("_")[1]
    token = get_token(callback.from_user.id)
    if not token:
        await callback.message.answer(t("not_logged_in", "uk"))
        await callback.answer()
        return
    try:
        headers = {"Authorization": f"Bearer {token}"}
        r = await asyncio.to_thread(
            requests.put,
            f"{BACKEND_URL}/language/current",
            json={"language": lang_code},
            headers=headers,
            timeout=10,
        )
        if r.status_code == 200:
            lang_name = (
                t("ukrainian", lang_code)
                if lang_code == "uk"
                else t("english", lang_code)
            )
            msg = f"{t('language_changed', lang_code)}: {lang_name}"
            await callback.message.edit_text(
                msg, reply_markup=make_main_menu(is_logged_in=True, language=lang_code)
            )
        else:
            await callback.message.answer(t("error", lang_code))
    except Exception as e:
        logger.error(f"Error changing language: {e}", exc_info=True)
        await callback.message.answer(t("error", "uk"))
    await callback.answer()

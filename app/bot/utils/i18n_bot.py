import requests
from app.core.config import settings
from app.core.i18n import TRANSLATIONS, get_translation

BACKEND_URL = settings.BACKEND_URL


async def get_user_language_from_api(token: str) -> str:
    try:
        headers = {"Authorization": f"Bearer {token}"}
        import asyncio

        r = await asyncio.to_thread(
            requests.get, f"{BACKEND_URL}/language/current", headers=headers, timeout=5
        )
        if r.status_code == 200:
            return r.json().get("language", "uk")
    except Exception:
        pass
    return "uk"


def t(key: str, language: str = "uk") -> str:
    return get_translation(key, language)


def make_language_menu(language: str = "uk"):
    from aiogram.utils.keyboard import InlineKeyboardBuilder

    t = lambda k: get_translation(k, language)
    kb = InlineKeyboardBuilder()
    kb.button(text=t("ukrainian"), callback_data="lang_uk")
    kb.button(text=t("english"), callback_data="lang_en")
    kb.button(text=t("back"), callback_data="back_main")
    kb.adjust(2, 1)
    return kb.as_markup()

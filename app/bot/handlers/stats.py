import asyncio
import logging
import requests
from aiogram import Bot, Router, types, F
from aiogram.filters import Command
from aiogram.types import BufferedInputFile
from app.bot.ui.messages import (
    esc,
    format_stats_chart_caption,
    format_weekly_report_html,
    format_weekly_table_rows,
    make_compact_chart_period_keyboard,
    make_stats_period_keyboard,
    merge_markup_with_stats_period,
    split_telegram_html,
)
from app.bot.utils.utils import (
    animate_wait_message,
    get_bot_lang,
    get_token,
    make_main_menu,
)
from app.core.config import settings
from app.core.i18n import get_translation

logger = logging.getLogger(__name__)
router = Router()
BACKEND_URL = settings.BACKEND_URL


def _response_looks_like_png(r: requests.Response) -> bool:
    if r.status_code != 200 or not r.content:
        return False
    return len(r.content) >= 8 and r.content[:8] == b"\x89PNG\r\n\x1a\n"


async def _stats_merged_keyboard(
    user_id: int, days: int, lang: str
) -> types.InlineKeyboardMarkup:
    from app.bot.handlers.admin import check_admin

    token = get_token(user_id)
    is_admin = await check_admin(token) if token else False
    period = make_stats_period_keyboard(lang, days)
    main = make_main_menu(is_logged_in=True, is_admin=is_admin, language=lang)
    return merge_markup_with_stats_period(period, main)


async def deliver_stats_chart(
    bot: Bot, chat_id: int, user_id: int, days: int = 7, *, compact: bool = False
) -> None:
    lang = await get_bot_lang(user_id)
    t = lambda k: get_translation(k, lang)
    token = get_token(user_id)
    if not token:
        await bot.send_message(chat_id, t("not_logged_in"))
        return
    headers = {"Authorization": f"Bearer {token}"}
    img_url = f"{BACKEND_URL}/stats/chart/image?days={days}&lang={lang}"
    chart_url = f"{BACKEND_URL}/stats/chart?days={days}"
    wait_msg = await bot.send_message(chat_id, t("wait_loading"))
    stop_event = asyncio.Event()
    animation_task = asyncio.create_task(animate_wait_message(wait_msg, stop_event))
    chart_payload: dict | None = None
    try:
        r_chart = await asyncio.to_thread(
            requests.get, chart_url, headers=headers, timeout=30
        )
        if r_chart.status_code == 200:
            chart_payload = r_chart.json()
        r_img = await asyncio.to_thread(
            requests.get, img_url, headers=headers, timeout=30
        )
    except Exception:
        stop_event.set()
        await animation_task
        try:
            await wait_msg.delete()
        except Exception as e:
            logger.warning("Failed to delete wait message: %s", e, exc_info=True)
        await bot.send_message(chat_id, t("something_wrong"))
        return
    stop_event.set()
    await animation_task
    try:
        await wait_msg.delete()
    except Exception as e:
        logger.warning("Failed to delete wait message: %s", e, exc_info=True)
    markup = (
        make_compact_chart_period_keyboard(lang, days)
        if compact
        else await _stats_merged_keyboard(user_id, days, lang)
    )
    if _response_looks_like_png(r_img):
        if compact:
            caption = f"<b>{esc(t('chart_visual_title'))}</b>\n<i>{esc(t('stats_days_range').format(n=days))}</i>\n<i>{esc(t('chart_compact_hint'))}</i>"
        else:
            caption = (
                format_stats_chart_caption(chart_payload, t)
                if chart_payload
                else f"<b>{t('weekly_stats_title')}</b>"
            )
        image = BufferedInputFile(r_img.content, filename="sleep_stats.png")
        await bot.send_photo(chat_id, photo=image, caption=caption, reply_markup=markup)
        return
    logger.warning(
        "chart image not PNG: status=%s ct=%s len=%s head=%s compact=%s",
        r_img.status_code,
        r_img.headers.get("content-type"),
        len(r_img.content or b""),
        (r_img.content or b"")[:80],
        compact,
    )
    data = None
    if chart_payload and chart_payload.get("data"):
        data = [
            {"date": d["date"], "avg_minutes": int(round(float(d["hours"]) * 60))}
            for d in chart_payload["data"]
        ]
    weekly_failed = False
    if not data:
        r2 = await asyncio.to_thread(
            requests.get,
            f"{BACKEND_URL}/stats/weekly?days={days}",
            headers=headers,
            timeout=15,
        )
        if r2.status_code != 200:
            weekly_failed = True
        else:
            raw = r2.json()
            if isinstance(raw, list):
                data = raw
    if not data:
        if weekly_failed:
            await bot.send_message(chat_id, t("failed_get_stats"), reply_markup=markup)
        else:
            await bot.send_message(chat_id, t("no_data"), reply_markup=markup)
        return
    table = format_weekly_table_rows(data, t)
    if compact:
        cap = f"<b>{esc(t('chart_visual_title'))}</b>\n<i>{esc(t('stats_days_range').format(n=days))}</i>\n\n<i>{esc(t('chart_image_unavailable'))}</i>"
    else:
        cap = (
            format_stats_chart_caption(chart_payload, t)
            if chart_payload
            else f"<b>{t('weekly_stats')}</b>"
        )
    body = cap + "\n\n" + table
    chunks = split_telegram_html(body)
    for i, chunk in enumerate(chunks):
        await bot.send_message(
            chat_id, chunk, reply_markup=markup if i == len(chunks) - 1 else None
        )


@router.callback_query(F.data == "stats")
async def show_stats(callback: types.CallbackQuery):
    await deliver_stats_chart(
        callback.bot, callback.message.chat.id, callback.from_user.id, days=7
    )
    await callback.answer()


@router.callback_query(F.data.startswith("stats_chart:"))
async def stats_change_period(callback: types.CallbackQuery):
    try:
        days = int(callback.data.split(":")[1])
    except (ValueError, IndexError):
        days = 7
    chat_id = callback.message.chat.id
    try:
        await callback.message.delete()
    except Exception as e:
        logger.debug("Could not delete stats message: %s", e)
    await deliver_stats_chart(
        callback.bot, chat_id, callback.from_user.id, days=days, compact=False
    )
    await callback.answer()


@router.callback_query(F.data.startswith("chart_p:"))
async def chart_compact_change_period(callback: types.CallbackQuery):
    try:
        days = int(callback.data.split(":")[1])
    except (ValueError, IndexError):
        days = 7
    chat_id = callback.message.chat.id
    try:
        await callback.message.delete()
    except Exception as e:
        logger.debug("Could not delete compact chart message: %s", e)
    await deliver_stats_chart(
        callback.bot, chat_id, callback.from_user.id, days=days, compact=True
    )
    await callback.answer()


@router.message(Command("stats"))
async def cmd_stats(message: types.Message):
    await deliver_stats_chart(
        message.bot, message.chat.id, message.from_user.id, days=7
    )


@router.message(Command("weekly_report"))
async def cmd_weekly_report(message: types.Message):
    lang = await get_bot_lang(message.from_user.id)
    t = lambda k: get_translation(k, lang)
    token = get_token(message.from_user.id)
    if not token:
        return await message.answer(t("not_logged_in"))
    headers = {"Authorization": f"Bearer {token}"}
    try:
        r = requests.get(f"{BACKEND_URL}/coach/report", headers=headers, timeout=60)
    except requests.RequestException:
        return await message.answer(t("something_wrong"))
    menu = make_main_menu(is_logged_in=True, language=lang)
    if r.status_code == 200:
        data = r.json()
        avg_hours = data.get("avg_hours")
        avg_quality = data.get("avg_quality")
        goal_range = data.get("goal_range")
        report_text = data.get("report") or ""
        msg = format_weekly_report_html(
            avg_hours, avg_quality, goal_range, report_text, t
        )
        chunks = split_telegram_html(msg)
        for i, chunk in enumerate(chunks):
            await message.answer(
                chunk, reply_markup=menu if i == len(chunks) - 1 else None
            )
    elif r.status_code == 404:
        await message.answer(t("no_data_yet"))
    else:
        await message.answer(t("failed_get_stats"))


@router.message(Command("month_report"))
async def cmd_month_report(message: types.Message):
    await deliver_stats_chart(
        message.bot, message.chat.id, message.from_user.id, days=30
    )

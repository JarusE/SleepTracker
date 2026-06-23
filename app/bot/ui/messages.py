from __future__ import annotations
import html
from collections.abc import Callable
from typing import Any
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

TELEGRAM_MAX_MESSAGE = 4096
SAFE_CHUNK = 3500


def esc(value: Any) -> str:
    return html.escape(str(value) if value is not None else "", quote=False)


def split_telegram_html(text: str, max_len: int = SAFE_CHUNK) -> list[str]:
    text = text.strip()
    if len(text) <= max_len:
        return [text] if text else []
    parts: list[str] = []
    rest = text
    while rest:
        if len(rest) <= max_len:
            parts.append(rest)
            break
        chunk = rest[:max_len]
        cut = chunk.rfind("\n\n")
        if cut < max_len // 2:
            cut = chunk.rfind("\n")
        if cut < max_len // 2:
            cut = max_len
        parts.append(rest[:cut].rstrip())
        rest = rest[cut:].lstrip()
    return parts


def progress_bar(fraction: float, width: int = 10) -> str:
    fraction = max(0.0, min(1.0, fraction))
    filled = int(round(fraction * width))
    filled = min(width, max(0, filled))
    return "█" * filled + "░" * (width - filled)


def format_stats_chart_caption(chart: dict, t: Callable[[str], str]) -> str:
    summ = chart.get("summary") or {}
    days = chart.get("range_days", 7)
    target = chart.get("target_hours")
    avg_h = summ.get("avg_sleep_hours")
    avg_q = summ.get("avg_quality")
    total = summ.get("total_sessions", 0)
    unit = esc(t("stats_caption_hours_unit"))
    lines = [
        f"<b>{esc(t('stats_caption_title'))}</b>",
        f"<i>{esc(t('stats_days_range').format(n=days))}</i>",
        "",
        f"• {esc(t('stats_caption_avg_sleep'))}: <code>{esc(avg_h)}</code>{unit}",
    ]
    if avg_q is not None:
        lines.append(
            f"• {esc(t('stats_caption_avg_quality'))}: <code>{esc(avg_q)}</code>/5"
        )
    tgt = "—" if target is None else round(float(target), 2)
    lines.append(f"• {esc(t('stats_caption_sessions'))}: <code>{esc(total)}</code>")
    lines.append(
        f"• {esc(t('stats_caption_goal_line'))}: <code>{esc(tgt)}</code>{unit}"
    )
    return "\n".join(lines)


def format_weekly_table_rows(rows: list[dict], t: Callable[[str], str]) -> str:
    if not rows:
        return ""
    plain_lines = [f"{t('tbl_date'):<12} {t('tbl_hours'):>6}", "─" * 22]
    for row in rows:
        d = str(row.get("date", ""))[:10]
        h = round((row.get("avg_minutes") or 0) / 60, 1)
        plain_lines.append(f"{d:<12} {h:>6}")
    return f"<pre>{esc(chr(10).join(plain_lines))}</pre>"


def format_sessions_page(
    sessions: list[dict], t: Callable[[str], str], page: int, per_page: int
) -> tuple[str, int]:
    total = len(sessions)
    if total == 0:
        return ("", 1)
    pages = max(1, (total + per_page - 1) // per_page)
    page = max(0, min(page, pages - 1))
    chunk = sessions[page * per_page : (page + 1) * per_page]
    lines = [
        f"<b>{esc(t('all_sessions'))}</b>",
        f"<i>{esc(t('sessions_page_indicator').format(current=page + 1, total=pages))}</i>",
        "",
    ]
    for item in chunk:
        lines.extend(_session_card_lines(item, t))
        lines.append("")
    text = "\n".join(lines).rstrip()
    return (text, pages)


def _session_card_lines(item: dict, t: Callable[[str], str]) -> list[str]:
    from datetime import datetime

    try:
        start = datetime.fromisoformat(item.get("start", "").replace("Z", "+00:00"))
        end = datetime.fromisoformat(item.get("end", "").replace("Z", "+00:00"))
        start_str = start.strftime("%Y-%m-%d %H:%M")
        end_str = end.strftime("%Y-%m-%d %H:%M")
    except Exception:
        start_str = str(item.get("start", "?"))
        end_str = str(item.get("end", "?"))
    quality = item.get("quality")
    q_text = str(quality) if quality is not None else "—"
    duration = item.get("duration_minutes")
    dur = f"{duration} {t('duration_min_short')}" if duration is not None else "—"
    return [
        f"▸ <b>{esc(start_str)}</b> → <b>{esc(end_str)}</b>",
        f"  {esc(t('duration'))}: <code>{esc(dur)}</code> · {esc(t('quality'))}: <code>{esc(q_text)}</code>/5",
    ]


def format_reminders_table(reminders: list[dict], t: Callable[[str], str]) -> str:
    if not reminders:
        return f"<i>{esc(t('no_reminders'))}</i>"
    h_time = t("rem_tbl_time")
    h_tz = t("rem_tbl_zone")
    h_st = t("rem_tbl_on")
    inner = [f"{h_time:<7} {h_tz:<12} {h_st}", "─" * 28]
    for r in reminders:
        tm = str(r.get("time_local", "?"))[:7]
        tz = str(r.get("tz", ""))[:12]
        st = "✓" if r.get("enabled") else "✗"
        inner.append(f"{tm:<7} {tz:<12} {st}")
    return f"<b>{esc(t('your_reminders'))}</b>\n\n<pre>{esc(chr(10).join(inner))}</pre>"


def format_goal_current_html(data: dict | None, t: Callable[[str], str]) -> str:
    if not data:
        return (
            f"<b>{esc(t('goal_current_title'))}</b>\n\n<i>{esc(t('goal_no_goal'))}</i>"
        )
    if "min_hours" in data:
        text = t("goal_hours_night").format(
            min=data["min_hours"], max=data["max_hours"]
        )
    else:
        text = t("goal_target_hours").format(hours=data["target_hours"])
    return f"<b>{esc(t('goal_current_title'))}</b>\n\n{esc(text)}"


def format_goal_progress_html(data: dict, t: Callable[[str], str]) -> str:
    goal_range = data.get("goal_range")
    goal_text = (
        t("goal_hours_night").format(min=goal_range[0], max=goal_range[1])
        if goal_range
        else t("goal_no_goal")
    )
    avg = round(data.get("avg_hours", 0), 2)
    eval_text = data.get("evaluation") or ""
    target_mid = None
    if goal_range:
        target_mid = (float(goal_range[0]) + float(goal_range[1])) / 2.0
    bar_line = ""
    if target_mid and target_mid > 0:
        frac = min(1.5, avg / target_mid) / 1.5
        bar_line = f"<code>{esc(progress_bar(frac))}</code> <i>{esc(t('goal_vs_target_hint'))}</i>"
    parts = [
        f"<b>{esc(t('goal_progress'))}</b>",
        "",
        f"• {esc(t('avg_hours').format(hours=avg))}",
        f"• {esc(t('goal_range'))}: {esc(goal_text)}",
    ]
    if bar_line:
        parts.append(bar_line)
    parts.append("")
    if eval_text:
        parts.append(f"<blockquote expandable>{esc(eval_text)}</blockquote>")
    return "\n".join(parts)


def format_advice_html(advice_text: str, avg: Any, t: Callable[[str], str]) -> str:
    body = esc(advice_text.strip()) if advice_text else esc(t("no_advice"))
    avg_line = esc(t("advice_avg").format(avg=avg))
    return (
        f"<b>{esc(t('advice_personalized_title'))}</b>\n\n<i>{avg_line}</i>\n\n{body}"
    )


def format_patterns_html(data: dict, t: Callable[[str], str]) -> str:
    parts = [f"<b>{esc(t('pattern_analysis_title'))}</b>", ""]
    patterns = data.get("patterns") or []
    if patterns:
        parts.append(f"<b>{esc(t('patterns_section'))}</b>")
        for p in patterns[:5]:
            parts.append(f"• {esc(p)}")
        parts.append("")
    trends = data.get("trends")
    if trends:
        parts.append(f"<b>{esc(t('trends_section'))}</b>")
        parts.append(esc(str(trends)))
        parts.append("")
    insights = data.get("insights")
    if insights:
        ins = str(insights)
        if len(ins) > 600:
            parts.append(f"<b>{esc(t('insights_section'))}</b>")
            parts.append(f"<blockquote expandable>{esc(ins)}</blockquote>")
        else:
            parts.append(f"<b>{esc(t('insights_section'))}</b> {esc(ins)}")
        parts.append("")
    recs = data.get("recommendations") or []
    if recs:
        parts.append(f"<b>{esc(t('recommendations_section'))}</b>")
        for r in recs[:5]:
            parts.append(f"• {esc(r)}")
    return "\n".join(parts).rstrip()


def format_prediction_html(data: dict, t: Callable[[str], str]) -> str:
    prediction = data.get("prediction")
    if not prediction:
        return esc(data.get("message") or t("failed_prediction"))
    unit = esc(t("stats_caption_hours_unit"))
    parts = [
        f"<b>{esc(t('prediction_title'))}</b>",
        "",
        f"• {esc(t('predicted_quality'))}: <code>{esc(prediction.get('quality'))}</code>/5",
        f"• {esc(t('predicted_hours'))}: <code>{esc(prediction.get('hours'))}</code>{unit}",
        f"• {esc(t('confidence'))}: <i>{esc(prediction.get('confidence', 'medium'))}</i>",
        "",
    ]
    reason = prediction.get("reasoning")
    if reason:
        parts.append(f"<b>{esc(t('reasoning'))}</b>")
        parts.append(f"<blockquote expandable>{esc(str(reason))}</blockquote>")
        parts.append("")
    recs = data.get("recommendations") or []
    if recs:
        parts.append(f"<b>{esc(t('recommendations_section'))}</b>")
        for r in recs[:5]:
            parts.append(f"• {esc(r)}")
    return "\n".join(parts).rstrip()


def format_sleep_saved_html(
    quality: int, feedback: str | None, t: Callable[[str], str]
) -> str:
    msg = f"<b>{esc(t('sleep_added'))}</b>\n\n{esc(t('sleep_added_quality').format(quality=quality))}"
    if feedback:
        msg += f"\n\n<blockquote expandable>{esc(feedback)}</blockquote>"
    return msg


def format_weekly_report_html(
    avg_hours: Any,
    avg_quality: Any,
    goal_range: list | None,
    report_text: str,
    t: Callable[[str], str],
) -> str:
    parts = [f"<b>{esc(t('weekly_report_title'))}</b>", ""]
    if avg_hours is not None:
        parts.append(f"• {esc(t('avg_hours').format(hours=avg_hours))}")
    if avg_quality:
        parts.append(f"• {esc(t('avg_quality_label').format(quality=avg_quality))}")
    if goal_range and len(goal_range) >= 2:
        parts.append(
            f"• {esc(t('goal_label').format(min=goal_range[0], max=goal_range[1]))}"
        )
    parts.append("")
    parts.append(esc(report_text.strip()))
    return "\n".join(parts)


def make_quality_rating_markup(t: Callable[[str], str]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for i in range(1, 6):
        label = t("quality_star_btn").format(n=i)
        kb.button(text=label, callback_data=f"quality:{i}")
    kb.adjust(5)
    return kb.as_markup()


def make_stats_period_keyboard(lang: str, current_days: int) -> InlineKeyboardMarkup:
    from app.core.i18n import get_translation

    t = lambda k: get_translation(k, lang)
    kb = InlineKeyboardBuilder()
    for d in (7, 14, 30):
        mark = "· " if d == current_days else ""
        kb.button(
            text=f"{mark}{t('stats_period_days').format(n=d)}",
            callback_data=f"stats_chart:{d}",
        )
    kb.adjust(3)
    return kb.as_markup()


def make_compact_chart_period_keyboard(
    lang: str, current_days: int
) -> InlineKeyboardMarkup:
    from app.core.i18n import get_translation

    t = lambda k: get_translation(k, lang)
    kb = InlineKeyboardBuilder()
    for d in (7, 14, 30):
        mark = "· " if d == current_days else ""
        kb.button(
            text=f"{mark}{t('stats_period_days').format(n=d)}",
            callback_data=f"chart_p:{d}",
        )
    kb.adjust(3)
    kb.row(InlineKeyboardButton(text=t("stats"), callback_data="stats"))
    kb.row(InlineKeyboardButton(text=t("back"), callback_data="back_main"))
    return kb.as_markup()


def merge_markup_with_stats_period(
    period_markup: InlineKeyboardMarkup, main_markup: InlineKeyboardMarkup
) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for row in period_markup.inline_keyboard:
        b.row(*row)
    for row in main_markup.inline_keyboard:
        b.row(*row)
    return b.as_markup()


def make_empty_sessions_markup(
    lang: str, *, is_logged_in: bool = True, is_admin: bool = False
) -> InlineKeyboardMarkup:
    from app.bot.utils.utils import make_main_menu
    from app.core.i18n import get_translation

    t = lambda k: get_translation(k, lang)
    main = make_main_menu(is_logged_in=is_logged_in, is_admin=is_admin, language=lang)
    b = InlineKeyboardBuilder()
    b.row(
        InlineKeyboardButton(
            text=t("sessions_chart_btn"), callback_data="sessions_open_chart"
        )
    )
    for row in main.inline_keyboard:
        b.row(*row)
    return b.as_markup()


def make_sessions_list_markup(
    page: int, total_pages: int, lang: str
) -> InlineKeyboardMarkup:
    from app.core.i18n import get_translation

    t = lambda k: get_translation(k, lang)
    kb = InlineKeyboardBuilder()
    buttons: list[InlineKeyboardButton] = []
    if page > 0:
        buttons.append(
            InlineKeyboardButton(
                text=t("sess_prev"), callback_data=f"sess_p:{page - 1}"
            )
        )
    buttons.append(
        InlineKeyboardButton(
            text=t("sess_page_btn").format(c=page + 1, t=total_pages),
            callback_data="noop",
        )
    )
    if page < total_pages - 1:
        buttons.append(
            InlineKeyboardButton(
                text=t("sess_next"), callback_data=f"sess_p:{page + 1}"
            )
        )
    kb.row(*buttons)
    kb.row(
        InlineKeyboardButton(
            text=t("sessions_chart_btn"), callback_data="sessions_open_chart"
        )
    )
    kb.row(InlineKeyboardButton(text=t("back"), callback_data="back_main"))
    return kb.as_markup()

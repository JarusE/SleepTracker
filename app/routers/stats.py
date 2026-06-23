from datetime import date, timedelta
from io import BytesIO
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlmodel import Session, and_, func, select
from app.core.auth import get_current_user, get_session
from app.domain.models import SleepGoal, SleepSession
from app.domain.models import User
from app.i18n import get_translation
from app.services.cache import cache
from app.services.chart_data import (
    build_chart_series,
    chart_period,
    count_sessions_in_period,
    fetch_daily_sleep_rows,
)

router = APIRouter(prefix="/stats", tags=["stats"])


def _matplotlib():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import ticker

    return (plt, ticker)


@router.get("/weekly")
def weekly_stats(
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
    days: int = Query(7, ge=1, le=30),
):
    start = date.today() - timedelta(days=days)
    rows = session.exec(
        select(
            func.date(SleepSession.start).label("d"),
            func.avg(SleepSession.duration_minutes).label("avg_min"),
        )
        .where(SleepSession.user_id == user.id, SleepSession.start >= start)
        .group_by(func.date(SleepSession.start))
        .order_by(func.date(SleepSession.start))
    ).all()
    return [{"date": str(r[0]), "avg_minutes": int(r[1] or 0)} for r in rows]


@router.get("/chart")
def sleep_chart(
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
    days: int = Query(7, ge=1, le=30),
):
    cache_key = f"sleep_chart:v4:{user.id}:{days}"
    cached = cache.get(cache_key)
    if cached:
        return cached
    period_start, period_end = chart_period(days)
    rows = fetch_daily_sleep_rows(session, user.id, period_start, period_end)
    data = build_chart_series(rows, period_start, period_end)
    total_sessions = count_sessions_in_period(
        session, user.id, period_start, period_end
    )
    days_with_data = [d for d in data if d["hours"] is not None]
    if days_with_data:
        avg_sleep_hours = round(
            sum((d["hours"] for d in days_with_data)) / len(days_with_data), 2
        )
        qualities = [d["quality"] for d in days_with_data if d["quality"] is not None]
        avg_quality = round(sum(qualities) / len(qualities), 2) if qualities else None
    else:
        avg_sleep_hours = 0.0
        avg_quality = None
    summary = {
        "total_sessions": int(total_sessions or 0),
        "avg_sleep_hours": avg_sleep_hours,
        "avg_quality": avg_quality,
    }
    goal = session.exec(
        select(SleepGoal)
        .where(SleepGoal.user_id == user.id)
        .order_by(SleepGoal.created_at.desc())
        .limit(1)
    ).first()
    target_hours = (goal.min_hours + goal.max_hours) / 2 if goal else 8.0
    result = {
        "range_days": days,
        "data": data,
        "target_hours": target_hours,
        "summary": summary,
    }
    cache.set(cache_key, result, ttl=900)
    return result


def _style_axis(ax, grid_c: str, ax_face: str, muted: str) -> None:
    ax.set_facecolor(ax_face)
    ax.tick_params(axis="y", colors=muted)
    ax.grid(True, color=grid_c, linestyle="-", linewidth=0.6, alpha=0.65)
    for spine in ax.spines.values():
        spine.set_color(grid_c)


@router.get("/chart/image")
def chart_image(
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
    days: int = Query(7, ge=1, le=30),
    lang: str = Query("uk"),
):
    if lang not in ("uk", "en"):
        lang = "uk"
    plt, ticker = _matplotlib()
    period_start, period_end = chart_period(days)
    rows = fetch_daily_sleep_rows(session, user.id, period_start, period_end)
    if not rows:
        raise HTTPException(status_code=404, detail="No data yet")
    data = build_chart_series(rows, period_start, period_end)
    dates = [d["date"] for d in data if d["hours"] is not None]
    hours = [float(d["hours"]) for d in data if d["hours"] is not None]
    qualities: list[float] = []
    for d in data:
        if d["hours"] is None:
            continue
        if d["quality"] is not None:
            qualities.append(float(d["quality"]))
        else:
            qualities.append(float("nan"))
    has_quality = any((q == q for q in qualities))
    goal = session.exec(
        select(SleepGoal)
        .where(SleepGoal.user_id == user.id)
        .order_by(SleepGoal.created_at.desc())
        .limit(1)
    ).first()
    target_hours = float((goal.min_hours + goal.max_hours) / 2) if goal else 8.0
    x = list(range(len(dates)))
    accent = "#7c9cff"
    accent_soft = "#5c6bc0"
    accent_q = "#c3a7f0"
    fg = "#e8eaed"
    muted = "#9aa3b2"
    grid_c = "#3d4450"
    face = "#1a1d24"
    ax_face = "#22262e"
    if has_quality:
        fig, (ax_h, ax_q) = plt.subplots(
            2,
            1,
            figsize=(7.2, 6.85),
            dpi=120,
            facecolor=face,
            sharex=True,
            gridspec_kw={"height_ratios": [1.22, 1.0], "hspace": 0.14},
        )
        fig.suptitle(
            get_translation("chart_img_title", lang).format(days=days),
            color=fg,
            fontsize=12,
            y=0.98,
        )
    else:
        fig, ax_h = plt.subplots(figsize=(7.2, 4.0), dpi=120, facecolor=face)
        ax_q = None
    _style_axis(ax_h, grid_c, ax_face, muted)
    ax_h.fill_between(x, hours, alpha=0.22, color=accent, zorder=1)
    ax_h.plot(x, hours, color=accent, marker="o", markersize=7, linewidth=2.4, zorder=3)
    y_min = max(0.0, min(min(hours), target_hours) - 1.0)
    y_max = max(max(hours), target_hours) + 1.0
    ax_h.set_ylim(y_min, y_max)
    ax_h.axhline(
        target_hours,
        color=accent_soft,
        linestyle=(0, (6, 4)),
        linewidth=1.5,
        alpha=0.95,
        zorder=2,
        label=get_translation("chart_legend_goal", lang),
    )
    ax_h.plot(
        [],
        [],
        color=accent,
        marker="o",
        linewidth=2.4,
        label=get_translation("chart_legend_sleep", lang),
    )
    ax_h.legend(
        frameon=True,
        facecolor=ax_face,
        edgecolor=grid_c,
        labelcolor=fg,
        fontsize=8,
        loc="upper right",
    )
    if has_quality:
        ax_h.set_ylabel(
            get_translation("chart_axis_hours", lang), color=muted, fontsize=10
        )
        ax_h.set_title(
            get_translation("chart_subplot_hours", lang),
            color=muted,
            fontsize=10,
            loc="left",
            pad=6,
        )
        plt.setp(ax_h.get_xticklabels(), visible=False)
        _style_axis(ax_q, grid_c, ax_face, muted)
        ax_q.fill_between(x, qualities, alpha=0.2, color=accent_q, zorder=1)
        ax_q.plot(
            x,
            qualities,
            color=accent_q,
            marker="s",
            markersize=6,
            linewidth=2.0,
            zorder=3,
            label=get_translation("chart_legend_quality", lang),
        )
        ax_q.set_ylim(0.5, 5.5)
        ax_q.yaxis.set_major_locator(ticker.MultipleLocator(1))
        ax_q.set_ylabel(get_translation("quality", lang), color=muted, fontsize=10)
        ax_q.set_title(
            get_translation("chart_subplot_quality", lang),
            color=muted,
            fontsize=10,
            loc="left",
            pad=6,
        )
        ax_q.legend(
            frameon=True,
            facecolor=ax_face,
            edgecolor=grid_c,
            labelcolor=fg,
            fontsize=8,
            loc="upper right",
        )
        ax_q.set_xticks(x)
        ax_q.set_xticklabels(
            [d[5:] if len(d) >= 10 else d for d in dates],
            rotation=35,
            ha="right",
            color=muted,
            fontsize=8,
        )
        ax_q.set_xlabel(
            get_translation("chart_axis_dates", lang), color=muted, fontsize=10
        )
    else:
        ax_h.set_title(
            get_translation("chart_img_title", lang).format(days=days),
            color=fg,
            fontsize=13,
            pad=12,
        )
        ax_h.set_xlabel(
            get_translation("chart_axis_dates", lang), color=muted, fontsize=10
        )
        ax_h.set_ylabel(
            get_translation("chart_axis_hours", lang), color=muted, fontsize=10
        )
        ax_h.set_xticks(x)
        ax_h.set_xticklabels(
            [d[5:] if len(d) >= 10 else d for d in dates],
            rotation=35,
            ha="right",
            color=muted,
            fontsize=8,
        )
    fig.patch.set_facecolor(face)
    buf = BytesIO()
    if has_quality:
        plt.tight_layout(rect=[0, 0, 1, 0.95])
    else:
        plt.tight_layout()
    plt.savefig(
        buf,
        format="png",
        facecolor=face,
        edgecolor="none",
        bbox_inches="tight",
        pad_inches=0.18,
    )
    plt.close(fig)
    buf.seek(0)
    return Response(content=buf.getvalue(), media_type="image/png")

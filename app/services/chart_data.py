from __future__ import annotations
from datetime import date, timedelta
from sqlmodel import Session, and_, func, select
from app.domain.models import SleepSession


def chart_period(days: int) -> tuple[date, date]:
    end = date.today()
    start = end - timedelta(days=days - 1)
    return (start, end)


def fetch_daily_sleep_rows(
    session: Session, user_id: int, start: date, end: date
) -> list[tuple]:
    return session.exec(
        select(
            func.date(SleepSession.start).label("d"),
            func.avg(SleepSession.duration_minutes).label("avg_min"),
            func.avg(SleepSession.quality).label("avg_quality"),
        )
        .where(
            and_(
                SleepSession.user_id == user_id,
                func.date(SleepSession.start) >= start,
                func.date(SleepSession.start) <= end,
            )
        )
        .group_by(func.date(SleepSession.start))
        .order_by(func.date(SleepSession.start))
    ).all()


def build_chart_series(rows: list[tuple], start: date, end: date) -> list[dict]:
    by_date: dict[str, dict] = {}
    for row in rows:
        day = str(row[0])
        by_date[day] = {
            "date": day,
            "hours": round((row[1] or 0) / 60, 2),
            "quality": round(row[2], 2) if row[2] is not None else None,
        }
    data: list[dict] = []
    current = start
    while current <= end:
        key = str(current)
        data.append(by_date.get(key, {"date": key, "hours": None, "quality": None}))
        current += timedelta(days=1)
    return data


def count_sessions_in_period(
    session: Session, user_id: int, start: date, end: date
) -> int:
    total = session.exec(
        select(func.count(SleepSession.id)).where(
            and_(
                SleepSession.user_id == user_id,
                func.date(SleepSession.start) >= start,
                func.date(SleepSession.start) <= end,
            )
        )
    ).one()
    return int(total or 0)

from datetime import datetime, date, timedelta
from fastapi import APIRouter, Depends, Query
from sqlmodel import select, func, Session, and_
from typing import Dict, Any
from app.core.auth import get_current_admin_user, get_current_user, User, get_session
from app.domain.models import SleepGoal, SleepSession
from app.services.cache import cache

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/ai-effectiveness")
def get_ai_effectiveness(
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
    days: int = Query(30, ge=7, le=365),
):
    cache_key = f"ai_effectiveness:{user.id}:{days}"
    cached = cache.get(cache_key)
    if cached:
        return cached
    since = datetime.combine(date.today() - timedelta(days=days), datetime.min.time())
    sessions = session.exec(
        select(SleepSession)
        .where(
            and_(
                SleepSession.user_id == user.id,
                SleepSession.start >= since,
                SleepSession.quality.isnot(None),
            )
        )
        .order_by(SleepSession.start)
    ).all()
    if len(sessions) < 7:
        return {
            "message": "Not enough data for analysis",
            "sessions_count": len(sessions),
        }
    first_half = sessions[: len(sessions) // 2]
    second_half = sessions[len(sessions) // 2 :]
    first_avg_quality = (
        sum((s.quality for s in first_half)) / len(first_half) if first_half else 0
    )
    second_avg_quality = (
        sum((s.quality for s in second_half)) / len(second_half) if second_half else 0
    )
    improvement = second_avg_quality - first_avg_quality
    result = {
        "period_days": days,
        "total_sessions": len(sessions),
        "first_half_avg_quality": round(first_avg_quality, 2),
        "second_half_avg_quality": round(second_avg_quality, 2),
        "quality_improvement": round(improvement, 2),
        "improvement_percentage": round(
            improvement / first_avg_quality * 100 if first_avg_quality > 0 else 0, 2
        ),
        "trend": (
            "improving"
            if improvement > 0.2
            else "stable" if improvement > -0.2 else "declining"
        ),
    }
    cache.set(cache_key, result, ttl=3600)
    return result


@router.get("/usage-statistics")
def get_usage_statistics(
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
    days: int = Query(30, ge=7, le=365),
):
    cache_key = f"usage_stats:{user.id}:{days}"
    cached = cache.get(cache_key)
    if cached:
        return cached
    since = datetime.combine(date.today() - timedelta(days=days), datetime.min.time())
    sessions_count = session.exec(
        select(func.count(SleepSession.id)).where(
            and_(SleepSession.user_id == user.id, SleepSession.start >= since)
        )
    ).one()
    active_days = session.exec(
        select(func.count(func.distinct(func.date(SleepSession.start)))).where(
            and_(SleepSession.user_id == user.id, SleepSession.start >= since)
        )
    ).one()
    goals_count = session.exec(
        select(func.count(SleepGoal.id)).where(
            and_(SleepGoal.user_id == user.id, SleepGoal.created_at >= since)
        )
    ).one()
    consistency = round(active_days / days * 100, 2) if days > 0 else 0
    result = {
        "period_days": days,
        "sessions_count": sessions_count,
        "active_days": active_days,
        "goals_set": goals_count,
        "consistency_score": consistency,
        "avg_sessions_per_day": round(sessions_count / days, 2) if days > 0 else 0,
        "engagement_level": (
            "high" if consistency > 70 else "medium" if consistency > 40 else "low"
        ),
    }
    cache.set(cache_key, result, ttl=1800)
    return result


@router.get("/sleep-impact-analysis")
def get_sleep_impact_analysis(
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
    days: int = Query(60, ge=30, le=365),
):
    cache_key = f"sleep_impact:{user.id}:{days}"
    cached = cache.get(cache_key)
    if cached:
        return cached
    since = datetime.combine(date.today() - timedelta(days=days), datetime.min.time())
    sessions = session.exec(
        select(SleepSession)
        .where(
            and_(
                SleepSession.user_id == user.id,
                SleepSession.start >= since,
                SleepSession.quality.isnot(None),
            )
        )
        .order_by(SleepSession.start)
    ).all()
    if len(sessions) < 14:
        return {
            "message": "Not enough data. Need at least 14 sessions with quality ratings.",
            "sessions_count": len(sessions),
        }
    split_point = len(sessions) // 2
    early_period = sessions[:split_point]
    recent_period = sessions[split_point:]

    def calculate_metrics(period_sessions):
        if not period_sessions:
            return {}
        avg_duration = sum((s.duration_minutes for s in period_sessions)) / len(
            period_sessions
        )
        avg_quality = sum((s.quality for s in period_sessions if s.quality)) / len(
            [s for s in period_sessions if s.quality]
        )
        durations = [s.duration_minutes for s in period_sessions]
        mean_duration = sum(durations) / len(durations)
        variance = sum(((d - mean_duration) ** 2 for d in durations)) / len(durations)
        std_dev = variance**0.5
        consistency = (
            100 - min(100, std_dev / mean_duration * 100) if mean_duration > 0 else 0
        )
        return {
            "avg_duration_hours": round(avg_duration / 60, 2),
            "avg_quality": round(avg_quality, 2),
            "consistency_score": round(consistency, 2),
            "sessions_count": len(period_sessions),
        }

    early_metrics = calculate_metrics(early_period)
    recent_metrics = calculate_metrics(recent_period)
    duration_change = recent_metrics.get("avg_duration_hours", 0) - early_metrics.get(
        "avg_duration_hours", 0
    )
    quality_change = recent_metrics.get("avg_quality", 0) - early_metrics.get(
        "avg_quality", 0
    )
    consistency_change = recent_metrics.get("consistency_score", 0) - early_metrics.get(
        "consistency_score", 0
    )
    result = {
        "analysis_period_days": days,
        "early_period": early_metrics,
        "recent_period": recent_metrics,
        "improvements": {
            "duration_change_hours": round(duration_change, 2),
            "quality_change": round(quality_change, 2),
            "consistency_change": round(consistency_change, 2),
        },
        "overall_assessment": (
            "significant_improvement"
            if quality_change > 0.5 and duration_change > 0.5
            else (
                "moderate_improvement"
                if quality_change > 0.2 or duration_change > 0.2
                else (
                    "stable"
                    if abs(quality_change) < 0.2 and abs(duration_change) < 0.2
                    else "needs_attention"
                )
            )
        ),
    }
    cache.set(cache_key, result, ttl=7200)
    return result


@router.get("/admin/system-metrics")
def get_system_metrics(
    session: Session = Depends(get_session),
    admin: User = Depends(get_current_admin_user),
    days: int = Query(7, ge=1, le=30),
):
    cache_key = f"system_metrics:{days}"
    cached = cache.get(cache_key)
    if cached:
        return cached
    since = datetime.combine(date.today() - timedelta(days=days), datetime.min.time())
    total_users = session.exec(select(func.count(User.id))).one()
    active_users = session.exec(
        select(func.count(func.distinct(SleepSession.user_id))).where(
            SleepSession.start >= since
        )
    ).one()
    total_sessions = session.exec(
        select(func.count(SleepSession.id)).where(SleepSession.start >= since)
    ).one()
    daily_stats = session.exec(
        select(
            func.date(SleepSession.start).label("date"),
            func.count(SleepSession.id).label("count"),
            func.count(func.distinct(SleepSession.user_id)).label("users"),
        )
        .where(SleepSession.start >= since)
        .group_by(func.date(SleepSession.start))
        .order_by(func.date(SleepSession.start))
    ).all()
    result = {
        "period_days": days,
        "total_users": total_users,
        "active_users": active_users,
        "total_sessions": total_sessions,
        "avg_sessions_per_day": round(total_sessions / days, 2) if days > 0 else 0,
        "daily_breakdown": [
            {"date": str(row[0]), "sessions": row[1], "active_users": row[2]}
            for row in daily_stats
        ],
    }
    cache.set(cache_key, result, ttl=900)
    return result

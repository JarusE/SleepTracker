from datetime import datetime, date, timedelta
from fastapi import APIRouter, Depends, Query, HTTPException, Request
from sqlmodel import select, func, Session
from typing import List, Dict, Any
from app.core.auth import get_current_admin_user, User, get_session
from app.domain.models import SleepGoal, SleepReminder, SleepSession
from app.services.audit_service import log_audit_event
from app.services.cache import cache

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/stats/overview")
def get_overview_stats(
    session: Session = Depends(get_session),
    admin: User = Depends(get_current_admin_user),
):
    cache_key = "admin_overview_stats"
    cached = cache.get(cache_key)
    if cached:
        return cached
    total_users = session.exec(select(func.count(User.id))).one()
    total_sessions = session.exec(select(func.count(SleepSession.id))).one()
    total_goals = session.exec(select(func.count(SleepGoal.id))).one()
    total_reminders = session.exec(select(func.count(SleepReminder.id))).one()
    since = datetime.combine(date.today() - timedelta(days=30), datetime.min.time())
    active_users = session.exec(
        select(func.count(func.distinct(SleepSession.user_id))).where(
            SleepSession.start >= since
        )
    ).one()
    avg_duration = (
        session.exec(select(func.avg(SleepSession.duration_minutes))).one() or 0
    )
    avg_quality = (
        session.exec(
            select(func.avg(SleepSession.quality)).where(
                SleepSession.quality.isnot(None)
            )
        ).one()
        or 0
    )
    result = {
        "total_users": total_users,
        "active_users": active_users,
        "total_sessions": total_sessions,
        "total_goals": total_goals,
        "total_reminders": total_reminders,
        "avg_sleep_hours": round(avg_duration / 60, 2) if avg_duration else 0,
        "avg_sleep_quality": round(avg_quality, 2) if avg_quality else 0,
    }
    cache.set(cache_key, result, ttl=300)
    return result


@router.get("/stats/users")
def get_users_stats(
    session: Session = Depends(get_session),
    admin: User = Depends(get_current_admin_user),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
):
    offset = (page - 1) * page_size
    total = session.exec(select(func.count(User.id))).one()
    users = session.exec(
        select(User).order_by(User.created_at.desc()).offset(offset).limit(page_size)
    ).all()
    result = []
    for user in users:
        session_count = session.exec(
            select(func.count(SleepSession.id)).where(SleepSession.user_id == user.id)
        ).one()
        last_session = session.exec(
            select(SleepSession)
            .where(SleepSession.user_id == user.id)
            .order_by(SleepSession.start.desc())
            .limit(1)
        ).first()
        avg_duration = (
            session.exec(
                select(func.avg(SleepSession.duration_minutes)).where(
                    SleepSession.user_id == user.id
                )
            ).one()
            or 0
        )
        result.append(
            {
                "id": user.id,
                "email": user.email,
                "is_admin": user.is_admin,
                "created_at": user.created_at.isoformat(),
                "total_sessions": session_count,
                "last_session": (
                    last_session.start.isoformat() if last_session else None
                ),
                "avg_sleep_hours": round(avg_duration / 60, 2) if avg_duration else 0,
            }
        )
    pages = (total + page_size - 1) // page_size if total > 0 else 0
    return {
        "items": result,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": pages,
    }


@router.get("/stats/sessions")
def get_sessions_stats(
    session: Session = Depends(get_session),
    admin: User = Depends(get_current_admin_user),
    days: int = Query(30, ge=1, le=365),
):
    cache_key = f"admin_sessions_stats:{days}"
    cached = cache.get(cache_key)
    if cached:
        return cached
    since = datetime.combine(date.today() - timedelta(days=days), datetime.min.time())
    daily_stats = session.exec(
        select(
            func.date(SleepSession.start).label("date"),
            func.count(SleepSession.id).label("count"),
            func.avg(SleepSession.duration_minutes).label("avg_minutes"),
            func.avg(SleepSession.quality).label("avg_quality"),
        )
        .where(SleepSession.start >= since)
        .group_by(func.date(SleepSession.start))
        .order_by(func.date(SleepSession.start))
    ).all()
    result = [
        {
            "date": str(row[0]),
            "sessions_count": row[1],
            "avg_hours": round(row[2] / 60, 2) if row[2] else 0,
            "avg_quality": round(row[3], 2) if row[3] else None,
        }
        for row in daily_stats
    ]
    cache.set(cache_key, result, ttl=600)
    return result


@router.get("/stats/activity")
def get_activity_stats(
    session: Session = Depends(get_session),
    admin: User = Depends(get_current_admin_user),
    days: int = Query(7, ge=1, le=30),
):
    since = datetime.combine(date.today() - timedelta(days=days), datetime.min.time())
    new_users = session.exec(
        select(
            func.date(User.created_at).label("date"), func.count(User.id).label("count")
        )
        .where(User.created_at >= since)
        .group_by(func.date(User.created_at))
        .order_by(func.date(User.created_at))
    ).all()
    sessions_per_day = session.exec(
        select(
            func.date(SleepSession.start).label("date"),
            func.count(SleepSession.id).label("count"),
            func.count(func.distinct(SleepSession.user_id)).label("users_count"),
        )
        .where(SleepSession.start >= since)
        .group_by(func.date(SleepSession.start))
        .order_by(func.date(SleepSession.start))
    ).all()
    return {
        "new_users": [{"date": str(row[0]), "count": row[1]} for row in new_users],
        "sessions": [
            {"date": str(row[0]), "count": row[1], "active_users": row[2]}
            for row in sessions_per_day
        ],
    }


@router.get("/users/{user_id}/details")
def get_user_details(
    user_id: int,
    session: Session = Depends(get_session),
    admin: User = Depends(get_current_admin_user),
):
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    sessions = session.exec(
        select(SleepSession)
        .where(SleepSession.user_id == user_id)
        .order_by(SleepSession.start.desc())
        .limit(10)
    ).all()
    goals = session.exec(
        select(SleepGoal)
        .where(SleepGoal.user_id == user_id)
        .order_by(SleepGoal.created_at.desc())
    ).all()
    reminders = session.exec(
        select(SleepReminder).where(SleepReminder.user_id == user_id)
    ).all()
    total_sessions = session.exec(
        select(func.count(SleepSession.id)).where(SleepSession.user_id == user_id)
    ).one()
    avg_duration = (
        session.exec(
            select(func.avg(SleepSession.duration_minutes)).where(
                SleepSession.user_id == user_id
            )
        ).one()
        or 0
    )
    avg_quality = (
        session.exec(
            select(func.avg(SleepSession.quality)).where(
                SleepSession.user_id == user_id, SleepSession.quality.isnot(None)
            )
        ).one()
        or 0
    )
    return {
        "user": {
            "id": user.id,
            "email": user.email,
            "is_admin": user.is_admin,
            "is_verified": user.is_verified,
            "created_at": user.created_at.isoformat(),
        },
        "statistics": {
            "total_sessions": total_sessions,
            "avg_sleep_hours": round(avg_duration / 60, 2) if avg_duration else 0,
            "avg_quality": round(avg_quality, 2) if avg_quality else None,
        },
        "recent_sessions": [
            {
                "id": s.id,
                "start": s.start.isoformat(),
                "end": s.end.isoformat(),
                "duration_minutes": s.duration_minutes,
                "quality": s.quality,
            }
            for s in sessions
        ],
        "goals": [
            {
                "id": g.id,
                "min_hours": g.min_hours,
                "max_hours": g.max_hours,
                "created_at": g.created_at.isoformat(),
            }
            for g in goals
        ],
        "reminders": [
            {
                "id": r.id,
                "time_local": str(r.time_local),
                "tz": r.tz,
                "enabled": r.enabled,
            }
            for r in reminders
        ],
    }


@router.post("/users/{user_id}/toggle-admin")
def toggle_admin_status(
    user_id: int,
    request: Request,
    session: Session = Depends(get_session),
    admin: User = Depends(get_current_admin_user),
):
    if user_id == admin.id:
        raise HTTPException(
            status_code=400, detail="Cannot change your own admin status"
        )
    user = session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    old_status = user.is_admin
    user.is_admin = not user.is_admin
    session.add(user)
    session.commit()
    session.refresh(user)
    log_audit_event(
        session=session,
        user_id=admin.id,
        action="admin_toggled",
        resource_type="user",
        resource_id=user_id,
        details={
            "target_user_email": user.email,
            "old_status": old_status,
            "new_status": user.is_admin,
        },
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        request_id=getattr(request.state, "request_id", None),
    )
    cache.delete(f"user:{user_id}")
    cache.clear_pattern("users:*")
    return {"id": user.id, "email": user.email, "is_admin": user.is_admin}

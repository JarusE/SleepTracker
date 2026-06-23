from datetime import datetime
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request
from sqlmodel import select, Session
from app.core.auth import get_current_user, get_session
from app.domain.models import SleepGoal, SleepSession
from app.domain.models import User
from app.domain.schemas import SessionCreate, SessionRead, SessionWithFeedback
from app.services.advice_generator import generate_sleep_advice
from app.utils.ai_text import first_summary_sentence
from app.utils.validation import validate_time_range, validate_quality, sanitize_notes
from app.services.cache import cache, invalidate_user_chart_cache
from app.services.telegram_notify import notify_new_sleep_session

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("", response_model=SessionWithFeedback, status_code=201)
def create_session(
    payload: SessionCreate,
    request: Request,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    try:
        start, end = validate_time_range(payload.start, payload.end)
        quality = validate_quality(payload.quality)
        notes = sanitize_notes(payload.notes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    duration = int((end - start).total_seconds() // 60)
    item = SleepSession(
        user_id=user.id,
        start=start,
        end=end,
        quality=quality,
        notes=notes,
        duration_minutes=duration,
    )
    session.add(item)
    goal = session.exec(
        select(SleepGoal)
        .where(SleepGoal.user_id == user.id)
        .order_by(SleepGoal.created_at.desc())
    ).first()
    hours = round(duration / 60, 2)
    goal_text = (
        f"The user's personal sleep goal (self-chosen target, not medical advice) is {goal.min_hours}-{goal.max_hours} hours per night."
        if goal
        else "The user has not set a personal sleep goal yet."
    )
    quality_text = f"Sleep quality: {quality or 'N/A'}"
    prompt = f"You are a sleep coach analyzing a single sleep session.\nSleep duration: {hours} hours\n{goal_text}\n{quality_text}\n\nGive 1-2 friendly sentences of personalized feedback comparing this session to the user's goal when relevant. Call that range their goal or target—never describe it as a 'recommended range' unless you clearly separate general population guidance from their goal.\nSuggest small improvements if needed."
    import hashlib

    language_code = user.language if user.language in ("uk", "en") else "uk"
    cache_key = f"session_feedback:{language_code}:{user.id}:{int(start.timestamp())}:{int(end.timestamp())}:{quality or 0}"
    feedback = generate_sleep_advice(
        prompt, cache_key=cache_key, language=user.language
    )
    feedback_summary = first_summary_sentence(feedback) or feedback[:200]
    session.commit()
    session.refresh(item)
    session.refresh(user)
    invalidate_user_chart_cache(user.id)
    if user.telegram_id:
        background_tasks.add_task(
            notify_new_sleep_session,
            user.telegram_id,
            item.duration_minutes,
            user.language or "uk",
        )
    return {
        "session": {
            "id": item.id,
            "start": item.start,
            "end": item.end,
            "quality": item.quality,
            "notes": item.notes,
            "duration_minutes": item.duration_minutes,
        },
        "feedback": feedback,
        "feedback_summary": feedback_summary,
    }


@router.get("", response_model=dict)
def list_sessions(
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
    since: datetime | None = None,
    until: datetime | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
):
    from sqlmodel import func

    q = select(SleepSession).where(SleepSession.user_id == user.id)
    count_q = select(func.count(SleepSession.id)).where(SleepSession.user_id == user.id)
    if since:
        q = q.where(SleepSession.start >= since)
        count_q = count_q.where(SleepSession.start >= since)
    if until:
        q = q.where(SleepSession.start <= until)
        count_q = count_q.where(SleepSession.start <= until)
    total = session.exec(count_q).one()
    offset = (page - 1) * page_size
    items = session.exec(
        q.order_by(SleepSession.start.desc()).offset(offset).limit(page_size)
    ).all()
    pages = (total + page_size - 1) // page_size if total > 0 else 0
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": pages,
    }

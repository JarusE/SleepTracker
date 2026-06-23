import json
from datetime import date, datetime, timedelta
from typing import Optional, List
from fastapi import APIRouter
from pydantic import BaseModel
from fastapi import Depends, HTTPException
from sqlmodel import Session, select
from app.core.auth import get_current_user, get_session
from app.domain.models import SleepGoal, SleepSession
from app.domain.models import User
from app.services.advice_generator import generate_sleep_advice

router = APIRouter(prefix="/goals", tags=["goals"])


class GoalSet(BaseModel):
    min_hours: float
    max_hours: float


class GoalRead(BaseModel):
    id: int
    min_hours: float
    max_hours: float
    created_at: datetime


class GoalParseRequest(BaseModel):
    text: str


class GoalParseResponse(BaseModel):
    min_hours: float
    max_hours: float


def extract_hours_from_text(text: str, language: str = "uk") -> Optional[dict]:
    prompt = f'The user describes their sleep goal.\nConvert to JSON with two numbers: min_hours and max_hours.\nExamples:\n- "I want to sleep 8 to 9 hours" -> {{{{ "min_hours": 8, "max_hours": 9 }}}}\n- "I want to sleep 7.5 hours" -> {{{{ "min_hours": 7.5, "max_hours": 7.5 }}}}\n- "Not less than 6, but not more than 8 hours" -> {{{{ "min_hours": 6, "max_hours": 8 }}}}\n"Reply with JSON only, dont include any other text.'
    response_text = generate_sleep_advice(prompt + "\n\n" + text, language=language)
    try:
        parsed = json.loads(response_text)
        if "min_hours" in parsed and "max_hours" in parsed:
            return parsed
    except:
        pass
    return {"min_hours": 7.0, "max_hours": 8.0}


@router.post("", response_model=GoalRead)
def set_goal(
    data: GoalSet,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    if data.min_hours > data.max_hours:
        raise HTTPException(
            status_code=400, detail="Min hours must be less than max hours"
        )
    old_goal = session.exec(
        select(SleepGoal).where(SleepGoal.user_id == user.id)
    ).first()
    if old_goal:
        session.delete(old_goal)
        session.commit()
    goal = SleepGoal(
        user_id=user.id,
        min_hours=data.min_hours,
        max_hours=data.max_hours,
        created_at=datetime.utcnow(),
    )
    session.add(goal)
    session.commit()
    session.refresh(goal)
    return goal


@router.get("", response_model=List[GoalRead])
def list_goals(
    session: Session = Depends(get_session), user: User = Depends(get_current_user)
):
    goals = session.exec(
        select(SleepGoal)
        .where(SleepGoal.user_id == user.id)
        .order_by(SleepGoal.created_at.desc())
    ).all()
    return goals


@router.get("/current", response_model=Optional[GoalRead])
def get_current_goal(
    session: Session = Depends(get_session), user: User = Depends(get_current_user)
):
    goal = session.exec(
        select(SleepGoal)
        .where(SleepGoal.user_id == user.id)
        .order_by(SleepGoal.created_at.desc())
    ).first()
    return goal


@router.post("/parse-only", response_model=GoalParseResponse)
def parse_goal_text_only(data: GoalParseRequest):
    parsed = extract_hours_from_text(data.text, language="uk")
    if not parsed:
        raise HTTPException(status_code=422, detail="Could not parse text")
    return GoalParseResponse(
        min_hours=parsed["min_hours"], max_hours=parsed["max_hours"]
    )


@router.post("/parse", response_model=GoalParseResponse)
def parse_goal_text(
    data: GoalParseRequest,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    parsed = extract_hours_from_text(data.text, language=user.language)
    if not parsed:
        raise HTTPException(status_code=422, detail="Could not parse text")
    goal = SleepGoal(
        user_id=user.id,
        min_hours=parsed["min_hours"],
        max_hours=parsed["max_hours"],
        created_at=datetime.utcnow(),
    )
    session.add(goal)
    session.commit()
    session.refresh(goal)
    return goal


@router.get("/evaluate")
def evaluate_goal(
    session: Session = Depends(get_session), user: User = Depends(get_current_user)
):
    goal = session.exec(
        select(SleepGoal)
        .where(SleepGoal.user_id == user.id)
        .order_by(SleepGoal.created_at.desc())
    ).first()
    if not goal:
        raise HTTPException(status_code=404, detail="No goal set yet")
    since = date.today() - timedelta(days=7)
    sessions = session.exec(
        select(SleepSession)
        .where(SleepSession.user_id == user.id)
        .where(SleepSession.start >= since)
        .order_by(SleepSession.start)
    ).all()
    if not sessions:
        raise HTTPException(status_code=404, detail="No data yet")
    avg_hours = sum((s.duration_minutes for s in sessions)) / len(sessions) / 60
    avg_quality = (
        sum((s.quality for s in sessions if s.quality is not None))
        / len([s for s in sessions if s.quality is not None])
        if any((s.quality is not None for s in sessions))
        else None0
    )
    if avg_hours < goal.min_hours:
        status = "below"
    elif avg_hours > goal.max_hours:
        status = "above"
    else:
        status = "within"
    summary = "\n".join(
        (
            f"{s.start.strftime('%Y-%m-%d')}: {round(s.duration_minutes / 60, 1)}h, quality: {s.quality or 'N/A'}"
            for s in sessions
        )
    )
    prompt = f"You are a sleep coach analyzing a user's sleep habits.\nGoal: {goal.min_hours} to {goal.max_hours} hours per night.\nAverage sleep duration: {avg_hours:.1f} hours.\nRecent sleep data:\n{summary}\n\nWrite 1-2 sentences of personalized feedback about whether the user meets their goal and how to improve."
    advice = generate_sleep_advice(prompt, language=user.language)
    return {
        "avg_hours": round(avg_hours, 2),
        "avg_quality": round(avg_quality, 2) if avg_quality is not None else None,
        "goal_range": [goal.min_hours, goal.max_hours],
        "status": status,
        "evaluation": advice,
    }


@router.get("/progress")
def goal_progress(
    session: Session = Depends(get_session), user: User = Depends(get_current_user)
):
    goal = session.exec(
        select(SleepGoal)
        .where(SleepGoal.user_id == user.id)
        .order_by(SleepGoal.created_at.desc())
    ).first()
    if not goal:
        raise HTTPException(status_code=404, detail="No goal set yet")
    target_hours = (goal.min_hours + goal.max_hours) / 2
    since = date.today() - timedelta(days=7)
    sessions = session.exec(
        select(SleepSession).where(
            SleepSession.user_id == user.id, SleepSession.start >= since
        )
    ).all()
    if not sessions:
        raise HTTPException(status_code=404, detail="No recent sleep sessions")
    avg = sum((s.duration_minutes for s in sessions)) / len(sessions) / 60
    pct = round(min(100.0, avg / target_hours * 100.0), 1)
    return {
        "goal_range": {"min_hours": goal.min_hours, "max_hours": goal.max_hours},
        "target_hours": round(target_hours, 1),
        "avg_hours": round(avg, 1),
        "progress_pct": pct,
    }


@router.get("/streak")
def sleep_streak(
    session: Session = Depends(get_session), user: User = Depends(get_current_user)
):
    goal = session.exec(
        select(SleepGoal)
        .where(SleepGoal.user_id == user.id)
        .order_by(SleepGoal.created_at.desc())
    ).first()
    if not goal:
        raise HTTPException(status_code=404, detail="No goal set yet")
    sessions = session.exec(
        select(SleepSession)
        .where(SleepSession.user_id == user.id)
        .order_by(SleepSession.start)
    ).all()
    streak = 0
    for s in sessions:
        hours = s.duration_minutes / 60
        if goal.min_hours <= hours <= goal.max_hours:
            streak += 1
        else:
            break
    return {"streak": streak}

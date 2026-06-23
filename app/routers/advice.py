from datetime import date, datetime, timedelta
from fastapi import APIRouter, Depends
from sqlmodel import Session, select
from app.core.auth import get_current_user, get_session
from app.domain.models import SleepSession
from app.domain.models import User
from app.services.advice_generator import generate_sleep_advice
from app.utils.ai_text import first_summary_sentence

router = APIRouter(prefix="/advice", tags=["advice"])


@router.get("")
def sleep_advice(
    session: Session = Depends(get_session), user: User = Depends(get_current_user)
):
    since = datetime.combine(date.today() - timedelta(days=7), datetime.min.time())
    sessions = session.exec(
        select(SleepSession)
        .where(SleepSession.user_id == user.id, SleepSession.start >= since)
        .order_by(SleepSession.start)
    ).all()
    if not sessions:
        return {"advice": "No data yet"}
    avg_hours = sum((s.duration_minutes for s in sessions)) / len(sessions) / 60
    session_summaries = []
    for s in sessions:
        date_str = s.start.strftime("%Y-%m-%d")
        hours = round(s.duration_minutes / 60, 2)
        quality = s.quality if s.quality is not None else "N/A"
        session_summaries.append(f"{date_str}: {hours} hours, quality: {quality}")
    summary_text = "\n".join(session_summaries)
    prompt = f"You are a sleep coach analyzing a user's sleep over the past 7 days.\nHere are his recent sleep sessions:\n{summary_text}\n\nAverage sleep duration: {avg_hours:.2f} hours\nBased on this data, write a short personalized advice for the user.\n(2-3 sentences) on how the user can improve their sleep quality.\nBe specific and friendly."
    advice = generate_sleep_advice(prompt, language=user.language)
    advice_summary = first_summary_sentence(advice) or advice[:200]
    return {
        "avg_hours": round(avg_hours, 2),
        "advice": advice,
        "advice_summary": advice_summary,
    }

import json
from datetime import date, timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import select, Session
from app.core.auth import get_current_user, User, get_session
from app.domain.models import SleepGoal, SleepSession
from app.services.advice_generator import generate_sleep_advice_with_status
from app.utils.ai_text import first_summary_sentence, strip_ai_markdown

router = APIRouter(prefix="/coach", tags=["coach"])


@router.get("/report")
def generate_weekly_report(
    session: Session = Depends(get_session), user: User = Depends(get_current_user)
):
    from datetime import datetime

    today = date.today()
    since = datetime.combine(today - timedelta(days=7), datetime.min.time())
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
        if any((s.quality for s in sessions))
        else None
    )
    goal = session.exec(
        select(SleepGoal)
        .where(SleepGoal.user_id == user.id)
        .order_by(SleepGoal.created_at.desc())
    ).first()
    goal_text = (
        f"Personal sleep goal (user-defined target, not a clinical recommendation): {goal.min_hours}-{goal.max_hours} hours per night."
        if goal
        else "No personal sleep goal set yet."
    )
    summary = "\n".join(
        (
            f"{s.start.strftime('%Y-%m-%d')}: {round(s.duration_minutes / 60, 2)}h, quality {s.quality or 'N/A'}"
            for s in sessions
        )
    )
    prompt = f"""You are a sleep coach creating a weekly progress report for a user.\nHere is his recent sleep data for the last 7 days:\n{summary}\n\nAverage sleep duration: {avg_hours:.2f} hours.\nAverage sleep quality: {avg_quality or 'N/A'}\n\n{goal_text}\n\nRespond with valid JSON only, no markdown, with exactly these keys:\n- "summary": string, 1-2 short sentences, main takeaway for the week (plain text)\n- "report": string, a fuller friendly report (about 3-5 sentences), plain text only\nWhen mentioning the goal hours, call them the user's goal or target—not a 'recommended range' unless you explicitly discuss general sleep guidelines as something separate from that goal.\nBe specific and friendly. No asterisks or markdown."""
    report_result = generate_sleep_advice_with_status(prompt, language=user.language)
    raw = report_result["text"].strip()
    if raw.startswith("```json"):
        raw = raw[7:]
    if raw.startswith("```"):
        raw = raw[3:]
    if raw.endswith("```"):
        raw = raw[:-3]
    raw = raw.strip()
    report_body = ""
    report_summary = ""
    try:
        data = json.loads(raw)
        report_body = strip_ai_markdown(str(data.get("report", "") or ""))
        report_summary = strip_ai_markdown(str(data.get("summary", "") or ""))
    except json.JSONDecodeError:
        report_body = strip_ai_markdown(raw)
        report_summary = first_summary_sentence(report_body)
    if not report_summary and report_body:
        report_summary = first_summary_sentence(report_body)
    if not report_body and report_summary:
        report_body = report_summary
    return {
        "avg_hours": round(avg_hours, 2),
        "avg_quality": round(avg_quality, 2) if avg_quality is not None else None,
        "goal_range": [goal.min_hours, goal.max_hours] if goal else None,
        "report": report_body,
        "report_summary": report_summary,
        "ai_status": report_result["ai_status"],
    }

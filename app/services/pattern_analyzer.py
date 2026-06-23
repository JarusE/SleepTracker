import logging
from datetime import datetime, date, timedelta
from typing import Any, Dict
from sqlmodel import Session, select
from app.domain.models import SleepGoal, SleepSession
from app.services.advice_generator import generate_sleep_advice_with_status
from app.utils.ai_text import first_summary_sentence, strip_ai_markdown

logger = logging.getLogger(__name__)


def _prediction_insufficient_msg(language: str) -> str:
    if language == "en":
        return "Not enough historical data for prediction. Need at least 5 sessions."
    return "Недостатньо історичних даних для прогнозу. Потрібно щонайменше 5 сесій."


def _prediction_parse_fail_msg(language: str) -> str:
    if language == "en":
        return "Unable to generate prediction at this time."
    return "Не вдалося згенерувати прогноз зараз."


def _prediction_service_fail_msg(language: str) -> str:
    if language == "en":
        return "Prediction service unavailable."
    return "Сервіс прогнозування тимчасово недоступний."


def _clean_str_list(items) -> list:
    if not items:
        return []
    out = []
    for x in items:
        if x is None:
            continue
        s = strip_ai_markdown(str(x))
        if s:
            out.append(s)
    return out


def analyze_sleep_patterns(
    session: Session, user_id: int, days: int = 30, language: str = "uk"
) -> Dict[str, Any]:
    since = datetime.combine(date.today() - timedelta(days=days), datetime.min.time())
    sessions = session.exec(
        select(SleepSession)
        .where(SleepSession.user_id == user_id)
        .where(SleepSession.start >= since)
        .order_by(SleepSession.start)
    ).all()
    if len(sessions) < 3:
        return {
            "summary": "",
            "patterns": [],
            "insights": "Not enough data for pattern analysis. Need at least 3 sessions.",
            "recommendations": [],
            "ai_status": "insufficient_data",
        }
    session_summaries = []
    for s in sessions:
        date_str = s.start.strftime("%Y-%m-%d")
        hours = round(s.duration_minutes / 60, 2)
        quality = s.quality if s.quality is not None else "N/A"
        weekday = s.start.strftime("%A")
        session_summaries.append(
            f"{date_str} ({weekday}): {hours}h, quality: {quality}"
        )
    data_text = "\n".join(session_summaries)
    avg_hours = sum((s.duration_minutes for s in sessions)) / len(sessions) / 60
    avg_quality = (
        sum((s.quality for s in sessions if s.quality is not None))
        / len([s for s in sessions if s.quality is not None])
        if any((s.quality is not None for s in sessions))
        else None
    )
    goal = session.exec(
        select(SleepGoal)
        .where(SleepGoal.user_id == user_id)
        .order_by(SleepGoal.created_at.desc())
    ).first()
    goal_text = (
        f"The user's personal sleep goal (self-chosen target, not medical advice) is {goal.min_hours}-{goal.max_hours} hours per night."
        if goal
        else "No personal sleep goal set."
    )
    prompt = f"""You are a sleep pattern analyst. Analyze the following sleep data and identify:\n1. Patterns (e.g., better sleep on weekends, consistent bedtime, etc.)\n2. Trends (improving, declining, stable)\n3. Specific insights about sleep quality and duration\n4. Actionable recommendations\n\nSleep data for the last {days} days:\n{data_text}\n\nAverage sleep duration: {avg_hours:.2f} hours\nAverage sleep quality: {avg_quality or 'N/A'}/5\n{goal_text}\n\nWhen referring to that range, call it the user's goal or target—never "recommended range" unless you clearly mean general population guidance, separate from the goal.\n\nProvide a structured analysis in JSON format with these keys:\n- summary: string, 1-2 short sentences, overall takeaway (plain text, no markdown)\n- patterns: array of identified patterns (plain text strings)\n- trends: description of trends\n- insights: key insights\n- recommendations: array of specific recommendations\nRespond with valid JSON only, no additional text. No asterisks or markdown."""
    try:
        ai_result = generate_sleep_advice_with_status(prompt, language=language)
        analysis_text = ai_result["text"]
        import json

        analysis_text = analysis_text.strip()
        if analysis_text.startswith("```json"):
            analysis_text = analysis_text[7:]
        if analysis_text.startswith("```"):
            analysis_text = analysis_text[3:]
        if analysis_text.endswith("```"):
            analysis_text = analysis_text[:-3]
        analysis_text = analysis_text.strip()
        try:
            analysis = json.loads(analysis_text)
            insights = strip_ai_markdown(
                str(analysis.get("insights", "") or "No specific insights available")
            )
            trends = strip_ai_markdown(
                str(analysis.get("trends", "") or "Unable to identify trends")
            )
            summary = strip_ai_markdown(str(analysis.get("summary", "") or ""))
            if not summary and insights:
                summary = first_summary_sentence(insights)
            return {
                "summary": summary,
                "patterns": _clean_str_list(analysis.get("patterns", [])),
                "trends": trends,
                "insights": insights,
                "recommendations": _clean_str_list(analysis.get("recommendations", [])),
                "avg_hours": round(avg_hours, 2),
                "avg_quality": round(avg_quality, 2) if avg_quality else None,
                "total_sessions": len(sessions),
                "ai_status": ai_result["ai_status"],
            }
        except json.JSONDecodeError:
            raw_insight = strip_ai_markdown(analysis_text[:500])
            return {
                "summary": first_summary_sentence(raw_insight),
                "patterns": [],
                "trends": "Analysis completed",
                "insights": raw_insight,
                "recommendations": [],
                "avg_hours": round(avg_hours, 2),
                "avg_quality": round(avg_quality, 2) if avg_quality else None,
                "total_sessions": len(sessions),
                "ai_status": "fallback",
            }
    except Exception as e:
        logger.error(f"Error in pattern analysis: {e}", exc_info=True)
        return {
            "summary": "",
            "patterns": [],
            "trends": "Analysis unavailable",
            "insights": "Unable to analyze patterns at this time.",
            "recommendations": [],
            "avg_hours": round(avg_hours, 2),
            "avg_quality": round(avg_quality, 2) if avg_quality else None,
            "total_sessions": len(sessions),
            "ai_status": "fallback",
        }


def predict_sleep_quality(
    session: Session, user_id: int, language: str = "uk"
) -> Dict[str, Any]:
    since = datetime.combine(date.today() - timedelta(days=14), datetime.min.time())
    sessions = session.exec(
        select(SleepSession)
        .where(SleepSession.user_id == user_id)
        .where(SleepSession.start >= since)
        .order_by(SleepSession.start)
    ).all()
    if len(sessions) < 5:
        return {
            "prediction": None,
            "confidence": "low",
            "message": _prediction_insufficient_msg(language),
            "ai_status": "insufficient_data",
        }
    goal = session.exec(
        select(SleepGoal)
        .where(SleepGoal.user_id == user_id)
        .order_by(SleepGoal.created_at.desc())
    ).first()
    goal_note = (
        f"The user's personal sleep goal is {goal.min_hours}-{goal.max_hours} hours per night (a self-chosen target, not a prescribed medical range)."
        if goal
        else "The user has not set a personal sleep goal."
    )
    recent_sessions = sessions[-7:] if len(sessions) >= 7 else sessions
    session_data = []
    for s in recent_sessions:
        weekday = s.start.strftime("%A")
        hours = round(s.duration_minutes / 60, 2)
        quality = s.quality if s.quality is not None else "N/A"
        session_data.append(f"{weekday}: {hours}h, quality: {quality}/5")
    today_weekday = datetime.now().strftime("%A")
    prompt = (
        f"""You are a sleep prediction expert. Based on the user's recent sleep history, predict their sleep quality for tonight ({today_weekday}) and provide recommendations.\n\n{goal_note} If you mention this span, call it their goal or target—not a "recommended range" unless you separately cite general guidance.\n\nRecent sleep history:\n"""
        + "\n".join(session_data)
        + f"\n\nProvide a JSON response with:\n- predicted_quality: number 1-5\n- predicted_hours: number\n- confidence: 'high', 'medium', or 'low'\n- summary: one short sentence, main forecast takeaway (plain text, no markdown)\n- reasoning: brief explanation\n- recommendations: array of 2-3 specific recommendations for tonight\nRespond with valid JSON only. No asterisks or markdown."
    )
    try:
        ai_result = generate_sleep_advice_with_status(prompt, language=language)
        prediction_text = ai_result["text"]
        import json

        prediction_text = prediction_text.strip()
        if prediction_text.startswith("```json"):
            prediction_text = prediction_text[7:]
        if prediction_text.startswith("```"):
            prediction_text = prediction_text[3:]
        if prediction_text.endswith("```"):
            prediction_text = prediction_text[:-3]
        prediction_text = prediction_text.strip()
        try:
            prediction = json.loads(prediction_text)
            reasoning = strip_ai_markdown(str(prediction.get("reasoning", "") or ""))
            summary = strip_ai_markdown(str(prediction.get("summary", "") or ""))
            if not summary and reasoning:
                summary = first_summary_sentence(reasoning)
            return {
                "prediction": {
                    "quality": prediction.get("predicted_quality"),
                    "hours": prediction.get("predicted_hours"),
                    "confidence": prediction.get("confidence", "medium"),
                    "reasoning": reasoning,
                    "summary": summary,
                },
                "recommendations": _clean_str_list(
                    prediction.get("recommendations", [])
                ),
                "based_on_sessions": len(recent_sessions),
                "ai_status": ai_result["ai_status"],
            }
        except json.JSONDecodeError:
            return {
                "prediction": None,
                "confidence": "low",
                "message": _prediction_parse_fail_msg(language),
                "ai_status": "fallback",
            }
    except Exception as e:
        logger.error(f"Error in sleep prediction: {e}", exc_info=True)
        return {
            "prediction": None,
            "confidence": "low",
            "message": _prediction_service_fail_msg(language),
            "ai_status": "fallback",
        }

from fastapi import APIRouter, Depends, Query
from sqlmodel import Session
from app.core.auth import get_current_user, User, get_session
from app.services.pattern_analyzer import analyze_sleep_patterns, predict_sleep_quality

router = APIRouter(prefix="/ai-analysis", tags=["AI Analysis"])


@router.get("/patterns")
def get_pattern_analysis(
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
    days: int = Query(30, ge=7, le=90),
):
    return analyze_sleep_patterns(session, user.id, days, user.language)


@router.get("/prediction")
def get_sleep_prediction(
    session: Session = Depends(get_session), user: User = Depends(get_current_user)
):
    return predict_sleep_quality(session, user.id, user.language)

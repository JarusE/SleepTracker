from datetime import datetime, date, timedelta
from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlmodel import select, Session
import csv
import json
from io import StringIO
from app.core.auth import get_current_user, User, get_session
from app.domain.models import SleepSession

router = APIRouter(prefix="/export", tags=["export"])


@router.get("/csv")
def export_sessions_csv(
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
    days: int = Query(30, ge=1, le=365),
):
    since = datetime.combine(date.today() - timedelta(days=days), datetime.min.time())
    sessions = session.exec(
        select(SleepSession)
        .where(SleepSession.user_id == user.id)
        .where(SleepSession.start >= since)
        .order_by(SleepSession.start)
    ).all()
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "Date Start",
            "Time Start",
            "Date End",
            "Time End",
            "Duration (hours)",
            "Duration (minutes)",
            "Quality",
            "Notes",
        ]
    )
    for s in sessions:
        writer.writerow(
            [
                s.start.date().isoformat(),
                s.start.time().isoformat(),
                s.end.date().isoformat(),
                s.end.time().isoformat(),
                round(s.duration_minutes / 60, 2),
                s.duration_minutes,
                s.quality or "",
                s.notes or "",
            ]
        )
    output.seek(0)
    filename = f"sleep_sessions_{date.today().isoformat()}.csv"
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.get("/json")
def export_sessions_json(
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
    days: int = Query(30, ge=1, le=365),
):
    since = datetime.combine(date.today() - timedelta(days=days), datetime.min.time())
    sessions = session.exec(
        select(SleepSession)
        .where(SleepSession.user_id == user.id)
        .where(SleepSession.start >= since)
        .order_by(SleepSession.start)
    ).all()
    data = {
        "export_date": datetime.utcnow().isoformat(),
        "period_days": days,
        "total_sessions": len(sessions),
        "sessions": [
            {
                "id": s.id,
                "start": s.start.isoformat(),
                "end": s.end.isoformat(),
                "duration_minutes": s.duration_minutes,
                "duration_hours": round(s.duration_minutes / 60, 2),
                "quality": s.quality,
                "notes": s.notes,
            }
            for s in sessions
        ],
    }
    filename = f"sleep_sessions_{date.today().isoformat()}.json"
    return Response(
        content=json.dumps(data, indent=2, ensure_ascii=False),
        media_type="application/json",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )

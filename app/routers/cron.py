from fastapi import APIRouter, Header, HTTPException
from app.core.config import settings
from app.services.reminder_dispatch import dispatch_due_reminders

router = APIRouter(prefix="/internal/cron", tags=["cron"])


@router.post("/reminders")
def cron_dispatch_reminders(x_cron_token: str | None = Header(default=None)):
    if not settings.DEBUG:
        if not x_cron_token or x_cron_token != settings.JWT_SECRET:
            raise HTTPException(status_code=403, detail="Forbidden")
    return dispatch_due_reminders()

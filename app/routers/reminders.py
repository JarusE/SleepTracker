from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select
from typing import List
from datetime import datetime
from app.db import get_session
from app.domain.models import SleepReminder
from app.domain.schemas import (
    SleepReminderCreate,
    SleepReminderRead,
    SleepReminderUpdate,
)
from app.core.auth import get_current_user
from app.domain.models import User

router = APIRouter(prefix="/reminders", tags=["Sleep Reminders"])


@router.post("", response_model=SleepReminderRead, status_code=status.HTTP_201_CREATED)
def create_reminder(
    payload: SleepReminderCreate,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    reminder = SleepReminder(
        user_id=user.id,
        time_local=payload.time_local,
        tz=payload.tz,
        enabled=payload.enabled,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    session.add(reminder)
    session.commit()
    session.refresh(reminder)
    return reminder


@router.get("", response_model=List[SleepReminderRead])
def list_reminders(
    session: Session = Depends(get_session), user=Depends(get_current_user)
):
    reminders = session.exec(
        select(SleepReminder).where(SleepReminder.user_id == user.id)
    ).all()
    return reminders


@router.patch("/{reminder_id}", response_model=SleepReminderRead)
def update_reminder(
    reminder_id: int,
    payload: SleepReminderUpdate,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    reminder = session.get(SleepReminder, reminder_id)
    if not reminder or reminder.user_id != user.id:
        raise HTTPException(status_code=404, detail="Reminder not found")
    update_data = payload.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(reminder, key, value)
    reminder.updated_at = datetime.utcnow()
    session.add(reminder)
    session.commit()
    session.refresh(reminder)
    return reminder


@router.delete("/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reminder(
    reminder_id: int,
    session: Session = Depends(get_session),
    user=Depends(get_current_user),
):
    reminder = session.get(SleepReminder, reminder_id)
    if not reminder or reminder.user_id != user.id:
        raise HTTPException(status_code=404, detail="Reminder not found")
    session.delete(reminder)
    session.commit()

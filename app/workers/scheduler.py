from apscheduler.schedulers.background import BackgroundScheduler
from loguru import logger
from app.services.reminder_dispatch import dispatch_due_reminders

sched = BackgroundScheduler()


def recompute_denorm():
    from datetime import datetime
    from sqlmodel import Session, select
    from app.db import engine
    from app.domain.models import SleepSession

    with Session(engine) as s:
        for ss in s.exec(select(SleepSession)).all():
            ss.duration_minutes = int((ss.end - ss.start).total_seconds() // 60)
        s.commit()
    logger.info("Denormalized sleep sessions updated")


def send_sleep_reminders():
    result = dispatch_due_reminders()
    logger.info("Sleep reminders dispatch: {}", result)


def start_scheduler():
    sched.add_job(recompute_denorm, "cron", hour=3, minute=0)
    sched.add_job(send_sleep_reminders, "interval", minutes=1)
    sched.start()
    logger.info("Scheduler started")


def stop_scheduler():
    if sched.running:
        sched.shutdown(wait=False)
        logger.info("Scheduler stopped")

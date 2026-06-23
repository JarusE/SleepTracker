"""
Script to seed fake sleep sessions for a specific date range.

Usage:
python -m scripts.seed_fake_data_range \
    --user-email user@example.com \
    --start-date 2026-03-01 \
    --end-date 2026-04-30 \
    [--force] [--seed 42]
"""
import argparse
import os
import random
import sys
from datetime import date, datetime, time, timedelta

from sqlmodel import delete, select

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db import get_session
from app.domain.models import SleepSession, User
from app.utils.validation import sanitize_notes, validate_quality, validate_time_range


SKIP_DAY_PROBABILITY = 0.22
START_HOUR_CHOICES = [21, 22, 23, 0, 1]
START_MINUTE_CHOICES = [0, 10, 15, 20, 30, 40, 45, 50]
QUALITY_CHOICES = [1, 2, 3, 4, 5]
QUALITY_WEIGHTS = [5, 12, 33, 35, 15]
NOTES_POOL = [
    None,
    None,
    None,
    None,
    "Slept well",
    "Woke up once",
    "Fell asleep later than usual",
    "Deep sleep night",
    "Light sleep, but rested",
]


def daterange(start_day: date, end_day: date):
    current = start_day
    while current <= end_day:
        yield current
        current += timedelta(days=1)


def build_sleep_session(user_id: int, current_day: date) -> SleepSession | None:
    if random.random() < SKIP_DAY_PROBABILITY:
        return None

    start_hour = random.choice(START_HOUR_CHOICES)
    start_minute = random.choice(START_MINUTE_CHOICES)
    start_dt = datetime.combine(current_day, time(hour=start_hour, minute=start_minute))

    duration_hours = random.uniform(5.5, 9.5)
    duration_minutes = int(duration_hours * 60)
    end_dt = start_dt + timedelta(minutes=duration_minutes)

    # Reuse app-level validation rules to keep generated data realistic.
    validate_time_range(start_dt, end_dt)
    quality = validate_quality(random.choices(QUALITY_CHOICES, weights=QUALITY_WEIGHTS, k=1)[0])
    notes = sanitize_notes(random.choice(NOTES_POOL))

    return SleepSession(
        user_id=user_id,
        start=start_dt,
        end=end_dt,
        quality=quality,
        notes=notes,
        duration_minutes=duration_minutes,
    )


def seed_fake_data_range(
    user_email: str,
    start_date: date,
    end_date: date,
    force: bool = False,
    seed: int | None = None,
) -> int:
    if end_date < start_date:
        raise ValueError("end-date must be greater than or equal to start-date")

    if seed is not None:
        random.seed(seed)

    session = next(get_session())
    try:
        user = session.exec(select(User).where(User.email == user_email)).first()
        if not user:
            raise ValueError(f"User {user_email} not found")

        if force:
            range_start = datetime.combine(start_date, time.min)
            range_end_exclusive = datetime.combine(end_date + timedelta(days=1), time.min)
            delete_stmt = delete(SleepSession).where(
                SleepSession.user_id == user.id,
                SleepSession.start >= range_start,
                SleepSession.start < range_end_exclusive,
            )
            deleted_count = session.exec(delete_stmt).rowcount or 0
            session.commit()
            print(
                f"Deleted {deleted_count} existing sessions for {user_email} "
                f"in range {start_date}..{end_date}"
            )

        sessions_to_insert: list[SleepSession] = []
        skipped_days = 0

        for current_day in daterange(start_date, end_date):
            session_row = build_sleep_session(user.id, current_day)
            if session_row is None:
                skipped_days += 1
                continue
            sessions_to_insert.append(session_row)

        for session_row in sessions_to_insert:
            session.add(session_row)
        session.commit()

        print(
            f"Created {len(sessions_to_insert)} sessions for {user_email}. "
            f"Skipped {skipped_days} days in {start_date}..{end_date}."
        )
        return len(sessions_to_insert)
    finally:
        session.close()


def parse_args():
    parser = argparse.ArgumentParser(
        description="Seed fake sleep sessions for one user in a date range"
    )
    parser.add_argument("--user-email", required=True, type=str, help="Target user email")
    parser.add_argument(
        "--start-date",
        required=True,
        type=date.fromisoformat,
        help="Start date in ISO format (YYYY-MM-DD)",
    )
    parser.add_argument(
        "--end-date",
        required=True,
        type=date.fromisoformat,
        help="End date in ISO format (YYYY-MM-DD)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Delete existing sessions in range before inserting",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Optional random seed for deterministic generation",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    try:
        seed_fake_data_range(
            user_email=args.user_email,
            start_date=args.start_date,
            end_date=args.end_date,
            force=args.force,
            seed=args.seed,
        )
    except Exception as exc:
        print(f"Error: {exc}")
        raise SystemExit(1) from exc

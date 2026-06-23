"""
Script to create fake data for testing statistics and charts.
Usage: python -m scripts.seed_fake_data [--days 60] [--user-email admin@example.com]

Creates fake sleep sessions, goals, and reminders for existing users.
"""
import sys
import os
import random
from datetime import datetime, timedelta, time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db import get_session
from app.domain.models import SleepGoal, SleepReminder, SleepSession, User
from sqlmodel import select


def seed_fake_data(days: int = 60, user_email: str | None = None, force: bool = False):
    """Create fake sleep sessions, goals, and reminders for users."""
    session = next(get_session())

    # Get users
    if user_email:
        users = session.exec(select(User).where(User.email == user_email)).all()
        if not users:
            print(f"User {user_email} not found")
            session.close()
            return
    else:
        users = session.exec(select(User)).all()
        if not users:
            print("No users found in database")
            session.close()
            return

    print(f"Seeding data for {len(users)} user(s), last {days} days...")

    for user in users:
        # Check existing sessions
        existing = session.exec(
            select(SleepSession).where(SleepSession.user_id == user.id)
        ).all()
        if existing and not force:
            print(f"  User {user.email}: already has {len(existing)} sessions, skipping (use --force to replace)")
            continue
        if existing and force:
            for ss in existing:
                session.delete(ss)
            session.commit()
            print(f"  User {user.email}: deleted {len(existing)} existing sessions")

        # Create sleep sessions for the past N days
        base_date = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        sessions_created = 0

        for day_offset in range(days):
            # Skip ~10% of days (occasional missed logging)
            if random.random() < 0.1:
                continue

            date = base_date - timedelta(days=day_offset)

            # Random sleep time: 21:00 - 00:30
            sleep_hour = random.randint(21, 23)
            sleep_minute = random.choice([0, 15, 30, 45])
            start = date.replace(hour=sleep_hour, minute=sleep_minute, second=0, microsecond=0)

            # Duration: 5-9 hours (random but realistic)
            duration_hours = random.uniform(5.5, 9.0)
            duration_minutes = int(duration_hours * 60)
            end = start + timedelta(minutes=duration_minutes)

            # Quality: 1-5, weighted towards 3-4
            quality = random.choices([1, 2, 3, 4, 5], weights=[5, 15, 35, 35, 10])[0]

            # Occasional notes
            notes = random.choice([None, None, None, "Good sleep", "Woke up once", "Slept well"])

            ss = SleepSession(
                user_id=user.id,
                start=start,
                end=end,
                quality=quality,
                notes=notes,
                duration_minutes=duration_minutes,
            )
            session.add(ss)
            sessions_created += 1

        session.commit()
        print(f"  User {user.email}: created {sessions_created} sleep sessions")

        # Create sleep goal if none exists (or replace if force)
        existing_goal = session.exec(
            select(SleepGoal).where(SleepGoal.user_id == user.id)
        ).first()
        if existing_goal and force:
            session.delete(existing_goal)
            session.commit()
            existing_goal = None
        if not existing_goal:
            goal = SleepGoal(
                user_id=user.id,
                min_hours=7.0,
                max_hours=9.0,
            )
            session.add(goal)
            session.commit()
            print(f"  User {user.email}: created sleep goal (7-9 hours)")

        # Create reminder if none exists (or replace if force)
        existing_reminder = session.exec(
            select(SleepReminder).where(SleepReminder.user_id == user.id)
        ).first()
        if existing_reminder and force:
            session.delete(existing_reminder)
            session.commit()
            existing_reminder = None
        if not existing_reminder:
            reminder = SleepReminder(
                user_id=user.id,
                time_local=time(22, 0),
                tz="Europe/Kyiv",
                enabled=True,
            )
            session.add(reminder)
            session.commit()
            print(f"  User {user.email}: created reminder (22:00)")

    session.close()
    print("Done!")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Seed fake data for testing")
    parser.add_argument("--days", type=int, default=60, help="Number of days of data (default: 60)")
    parser.add_argument("--user-email", type=str, default=None, help="Seed only for this user email")
    parser.add_argument("--force", action="store_true", help="Replace existing data (delete and recreate)")
    args = parser.parse_args()

    seed_fake_data(days=args.days, user_email=args.user_email, force=args.force)

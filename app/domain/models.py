from datetime import date, datetime, time
from typing import List, Optional
from sqlmodel import Field, Relationship, SQLModel


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True)
    hashed_password: str
    is_verified: bool = Field(default=False)
    is_admin: bool = Field(default=False, index=True)
    language: str = Field(default="uk", index=True)
    telegram_id: Optional[int] = Field(default=None, index=True, unique=True)
    verification_token: Optional[str] = Field(default=None, index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    sessions: List["SleepSession"] = Relationship(back_populates="user")


class SleepSession(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    start: datetime
    end: datetime
    quality: Optional[int] = Field(default=None, ge=1, le=5)
    notes: Optional[str] = None
    duration_minutes: int = 0
    user: User = Relationship(back_populates="sessions")


class SleepGoal(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    min_hours: float = Field(gt=0, le=24)
    max_hours: float = Field(gt=0, le=24)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class SleepReminder(SQLModel, table=True):
    __tablename__ = "sleep_reminders"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    time_local: time
    tz: str = Field(default="Europe/Kyiv")
    enabled: bool = Field(default=True)
    last_sent_date: Optional[date] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class TelegramBotSession(SQLModel, table=True):
    __tablename__ = "telegram_bot_sessions"
    telegram_id: int = Field(primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class BotLinkCode(SQLModel, table=True):
    __tablename__ = "bot_link_codes"
    code: str = Field(primary_key=True, max_length=80)
    user_id: int = Field(foreign_key="user.id", index=True)
    expires_at: datetime = Field(index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class AuditLog(SQLModel, table=True):
    __tablename__ = "audit_logs"
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    action: str = Field(index=True)
    resource_type: str = Field(index=True)
    resource_id: Optional[int] = None
    details: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    request_id: Optional[str] = None

from datetime import date, datetime, time
from pydantic import BaseModel, EmailStr, Field, field_validator


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class UserRead(BaseModel):
    id: int
    email: EmailStr
    is_admin: bool = False

    class Config:
        from_attributes = True


class UserMeResponse(BaseModel):
    id: int
    email: EmailStr
    is_admin: bool = False
    telegram_linked: bool = False

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginResponse(Token):
    id: int
    email: EmailStr
    is_admin: bool = False
    telegram_linked: bool = False


class BotLinkCreateResponse(BaseModel):
    code: str
    expires_in: int


class BotLinkConsumeRequest(BaseModel):
    code: str = Field(min_length=8, max_length=80)
    telegram_user_id: int = Field(gt=0)


class SessionCreate(BaseModel):
    start: datetime
    end: datetime
    quality: int | None = None
    notes: str | None = None

    @field_validator("quality")
    @classmethod
    def validate_quality(cls, v):
        if v is not None and (v < 1 or v > 5):
            raise ValueError("Quality must be between 1 and 5")
        return v

    @field_validator("notes")
    @classmethod
    def validate_notes(cls, v):
        if v and len(v) > 1000:
            raise ValueError("Notes cannot exceed 1000 characters")
        return v


class SessionRead(BaseModel):
    id: int
    start: datetime
    end: datetime
    quality: int | None
    notes: str | None
    duration_minutes: int

    class Config:
        from_attributes = True


class GoalSet(BaseModel):
    target_hours: float = Field(gt=1, le=24)


class GoalRead(BaseModel):
    id: int
    target_hours: float

    class Config:
        from_attributes = True


class SleepReminderBase(BaseModel):
    time_local: time
    tz: str = "Europe/Kyiv"
    enabled: bool = True


class SleepReminderCreate(SleepReminderBase):
    pass


class SleepReminderUpdate(BaseModel):
    time_local: time | None = None
    tz: str | None = None
    enabled: bool | None = None


class SleepReminderRead(SleepReminderBase):
    id: int
    user_id: int
    last_sent_date: date | None = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class SessionWithFeedback(BaseModel):
    session: SessionRead
    feedback: str
    feedback_summary: str = ""

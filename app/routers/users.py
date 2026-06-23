from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from app.core.auth import (
    get_current_admin_user,
    get_current_user,
    get_session,
    hash_password,
)
from app.domain.models import User
from app.domain.schemas import UserCreate, UserMeResponse, UserRead
from app.utils.validation import sanitize_email

router = APIRouter(prefix="/users", tags=["users"])


@router.post("", response_model=UserRead, status_code=201)
def register(payload: UserCreate, session: Session = Depends(get_session)):
    try:
        sanitized_email = sanitize_email(payload.email)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if session.exec(select(User).where(User.email == sanitized_email)).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    if len(payload.password) < 8:
        raise HTTPException(
            status_code=400, detail="Password must be at least 8 characters"
        )
    user = User(email=sanitized_email, hashed_password=hash_password(payload.password))
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@router.get("/me", response_model=UserMeResponse)
def get_me(user: User = Depends(get_current_user)):
    return UserMeResponse(
        id=user.id,
        email=user.email,
        is_admin=user.is_admin,
        telegram_linked=user.telegram_id is not None,
    )


@router.get("/check")
def check_user(
    email: str,
    session: Session = Depends(get_session),
    _: User = Depends(get_current_admin_user),
):
    user = session.exec(select(User).where(User.email == email)).first()
    return {"exists": bool(user)}

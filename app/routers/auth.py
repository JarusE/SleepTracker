from fastapi import APIRouter, Depends, Form, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select
from app.core.auth import (
    create_access_token,
    get_current_user,
    get_session,
    hash_password,
    verify_password,
)
from app.domain.schemas import (
    BotLinkConsumeRequest,
    BotLinkCreateResponse,
    LoginResponse,
    Token,
)
from app.domain.models import User
from app.services.bot_link_service import create_link_code, consume_link_code_api

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterRequest(BaseModel):
    email: str
    password: str


@router.post("/token", response_model=LoginResponse)
def login_for_access_token(
    session: Session = Depends(get_session), email: str = Form(), password: str = Form()
):
    user = session.exec(select(User).where(User.email == email)).first()
    if not user or not verify_password(password, user.hashed_password):
        raise HTTPException(401, "Incorrect email or password")
    token = create_access_token({"sub": user.email})
    return LoginResponse(
        access_token=token,
        token_type="bearer",
        id=user.id,
        email=user.email,
        is_admin=bool(user.is_admin),
        telegram_linked=user.telegram_id is not None,
    )


@router.post("/register", status_code=201)
def register_user(data: RegisterRequest, session: Session = Depends(get_session)):
    existing = session.exec(select(User).where(User.email == data.email)).first()
    if existing:
        raise HTTPException(400, "Email already registered")
    user = User(
        email=data.email,
        hashed_password=hash_password(data.password),
        is_verified=True,
        verification_token=None,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return {"message": "User created"}


@router.post("/bot-link", response_model=BotLinkCreateResponse)
def create_bot_link(
    user: User = Depends(get_current_user), session: Session = Depends(get_session)
):
    code, expires_in = create_link_code(session, user.id)
    return BotLinkCreateResponse(code=code, expires_in=expires_in)


@router.post("/bot-link/consume", response_model=Token)
def consume_bot_link(
    data: BotLinkConsumeRequest, session: Session = Depends(get_session)
):
    token = consume_link_code_api(session, data.code, data.telegram_user_id)
    return Token(access_token=token, token_type="bearer")

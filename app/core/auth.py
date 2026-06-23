import logging
from datetime import datetime, timedelta
from fastapi import Depends, HTTPException
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
    OAuth2PasswordBearer,
)
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlmodel import Session, select
from app.core.config import settings
from app.db import get_session
from app.domain.models import User

logger = logging.getLogger(__name__)
pwd_ctx = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
oauth2 = OAuth2PasswordBearer(tokenUrl="auth/token")
bearer = HTTPBearer(auto_error=False)


def hash_password(password: str | bytes) -> str:
    if isinstance(password, bytes):
        password = password.decode("utf-8", "ignore")
    return pwd_ctx.hash(password)


def verify_password(password: str | bytes, hashed_password: str) -> bool:
    if isinstance(password, bytes):
        password = password.decode("utf-8", "ignore")
    return pwd_ctx.verify(password, hashed_password)


def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALG)


def get_current_user(
    session: Session = Depends(get_session),
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> User:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    token_str = credentials.credentials
    logger.debug("Validating JWT token for current user")
    try:
        payload = jwt.decode(
            token_str, settings.JWT_SECRET, algorithms=[settings.JWT_ALG]
        )
        email: str = payload.get("sub")
        if not email:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    user = session.exec(select(User).where(User.email == email)).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


def get_current_admin_user(user: User = Depends(get_current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    return user

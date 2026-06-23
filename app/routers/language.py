from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session
from app.core.auth import get_current_user, User, get_session
from app.core.i18n import TRANSLATIONS

router = APIRouter(prefix="/language", tags=["Language"])


class LanguageUpdate(BaseModel):
    language: str


@router.get("/available")
def get_available_languages():
    return {
        "languages": [
            {"code": "uk", "name": "Українська"},
            {"code": "en", "name": "English"},
        ],
        "default": "uk",
    }


@router.get("/current")
def get_current_language(user: User = Depends(get_current_user)):
    return {
        "language": user.language or "uk",
        "name": "Українська" if user.language == "uk" else "English",
    }


@router.put("/current")
def update_language(
    payload: LanguageUpdate,
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
):
    if payload.language not in TRANSLATIONS:
        raise HTTPException(
            status_code=400, detail="Unsupported language. Use 'uk' or 'en'"
        )
    user.language = payload.language
    session.add(user)
    session.commit()
    session.refresh(user)
    return {"language": user.language, "message": "Language updated successfully"}


@router.get("/translations")
def get_translations(language: str = "uk", user: User = Depends(get_current_user)):
    lang = language if language in TRANSLATIONS else user.language or "uk"
    return {"language": lang, "translations": TRANSLATIONS.get(lang, {})}

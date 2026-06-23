import logging
import os
import time
import hashlib
import re
import json
import base64
from typing import Dict, Any
from app.core.config import settings
from app.services.cache import cache
from app.utils.ai_text import strip_ai_markdown

logger = logging.getLogger(__name__)
if settings.GOOGLE_APPLICATION_CREDENTIALS:
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = (
        settings.GOOGLE_APPLICATION_CREDENTIALS
    )
_ai_metrics = {
    "total_requests": 0,
    "successful_requests": 0,
    "failed_requests": 0,
    "total_tokens": 0,
    "total_response_time": 0.0,
}
_FALLBACK_ADVICE_UK = "Намагайтеся лягати спати й прокидатися в один і той самий час, уникайте кофеїну після обіду та залишайте спальню темною і прохолодною."
_FALLBACK_ADVICE_EN = "Maintain a regular sleep schedule, limit caffeine after noon, and keep your bedroom dark, quiet, and cool."
_EMPTY_RESPONSE_UK = "Тримайте стабільний розклад сну й орієнтуйтеся приблизно на 7–9 годин ночі, якщо це підходить саме вам."
_EMPTY_RESPONSE_EN = "Keep a consistent sleep schedule and aim for about 7–9 hours per night if that fits you."


def _looks_like_ukrainian(text: str) -> bool:
    return bool(re.search("[А-Яа-яІіЇїЄєҐґ]", text))


def init_vertex_client():
    from google.oauth2 import service_account
    from vertexai import init

    credentials_json = settings.GOOGLE_APPLICATION_CREDENTIALS_JSON
    if credentials_json:
        try:
            payload = credentials_json.strip()
            if payload and (not payload.startswith("{")):
                payload = base64.b64decode(payload).decode("utf-8")
            credentials_info = json.loads(payload)
            credentials = service_account.Credentials.from_service_account_info(
                credentials_info
            )
            init(
                project=settings.GCP_PROJECT,
                location=settings.GCP_LOCATION,
                credentials=credentials,
            )
            return
        except Exception as e:
            logger.error(
                f"Failed to parse GOOGLE_APPLICATION_CREDENTIALS_JSON: {e}",
                exc_info=True,
            )
    init(project=settings.GCP_PROJECT, location=settings.GCP_LOCATION)


def get_ai_metrics() -> Dict[str, Any]:
    avg_response_time = (
        _ai_metrics["total_response_time"] / _ai_metrics["successful_requests"]
        if _ai_metrics["successful_requests"] > 0
        else 0
    )
    success_rate = (
        _ai_metrics["successful_requests"] / _ai_metrics["total_requests"] * 100
        if _ai_metrics["total_requests"] > 0
        else 0
    )
    return {
        "total_requests": _ai_metrics["total_requests"],
        "successful_requests": _ai_metrics["successful_requests"],
        "failed_requests": _ai_metrics["failed_requests"],
        "success_rate_percent": round(success_rate, 2),
        "avg_response_time_ms": round(avg_response_time * 1000, 2),
        "total_tokens": _ai_metrics["total_tokens"],
    }


def generate_sleep_advice_with_status(
    prompt: str, cache_key: str = None, use_cache: bool = True, language: str = "uk"
) -> Dict[str, str]:
    language_code = "en" if language == "en" else "uk"
    language_instruction = (
        "Respond only in English. Do not use Ukrainian."
        if language_code == "en"
        else "Відповідай лише українською мовою (кирилиця). Не використовуй англійську."
    )
    localized_prompt = f"{language_instruction}\n\n{prompt}"
    if not cache_key and use_cache:
        cache_key = f"ai_advice:v3:{language_code}:{hashlib.md5(localized_prompt.encode()).hexdigest()}"
    if cache_key and use_cache:
        cached = cache.get(cache_key)
        if cached:
            logger.debug("Returning cached AI advice")
            return {"text": strip_ai_markdown(cached), "ai_status": "ok"}
    _ai_metrics["total_requests"] += 1
    start_time = time.time()
    try:
        from vertexai.generative_models import GenerativeModel

        init_vertex_client()
        if not settings.GEMINI_MODEL:
            raise ValueError("GEMINI_MODEL is not configured")
        model = GenerativeModel(
            model_name=settings.GEMINI_MODEL,
            system_instruction=[
                language_instruction,
                "If the prompt is in another language, still return the final answer only in the requested language.",
                "Do not use Markdown or other markup: no asterisks, no bold/italic markers, no backticks, no # headings, no bullet markdown. Use plain sentences only.",
            ],
        )
        response = model.generate_content(localized_prompt)
        text = ""
        if hasattr(response, "candidates") and response.candidates:
            parts = response.candidates[0].content.parts
            if parts and hasattr(parts[0], "text"):
                text = parts[0].text.strip()
        if hasattr(response, "usage_metadata"):
            _ai_metrics["total_tokens"] += getattr(
                response.usage_metadata, "total_token_count", 0
            )
        empty_default = (
            _EMPTY_RESPONSE_EN if language_code == "en" else _EMPTY_RESPONSE_UK
        )
        result = text.strip() or empty_default
        if language_code == "uk" and result and (not _looks_like_ukrainian(result)):
            translation_prompt = f"Переклади цей текст українською мовою. Поверни лише переклад без додаткових коментарів:\n\n{result}"
            translation_response = model.generate_content(translation_prompt)
            if (
                hasattr(translation_response, "candidates")
                and translation_response.candidates
                and translation_response.candidates[0].content.parts
                and hasattr(translation_response.candidates[0].content.parts[0], "text")
            ):
                translated_text = (
                    translation_response.candidates[0].content.parts[0].text.strip()
                )
                if translated_text:
                    result = translated_text
        if language_code == "uk" and result and (not _looks_like_ukrainian(result)):
            result = _FALLBACK_ADVICE_UK
        result = strip_ai_markdown(result)
        response_time = time.time() - start_time
        _ai_metrics["successful_requests"] += 1
        _ai_metrics["total_response_time"] += response_time
        logger.info(
            "AI advice generated successfully",
            extra={
                "response_time_ms": response_time * 1000,
                "model": settings.GEMINI_MODEL,
            },
        )
        if cache_key:
            cache.set(cache_key, result, ttl=3600)
        return {"text": result, "ai_status": "ok"}
    except ValueError as e:
        _ai_metrics["failed_requests"] += 1
        logger.error(f"Configuration error generating advice: {e}", exc_info=True)
        fb = _FALLBACK_ADVICE_EN if language_code == "en" else _FALLBACK_ADVICE_UK
        return {"text": strip_ai_markdown(fb), "ai_status": "fallback"}
    except Exception as e:
        _ai_metrics["failed_requests"] += 1
        response_time = time.time() - start_time
        logger.error(
            f"Error generating advice: {e}",
            exc_info=True,
            extra={"response_time_ms": response_time * 1000},
        )
        fb = _FALLBACK_ADVICE_EN if language_code == "en" else _FALLBACK_ADVICE_UK
        return {"text": strip_ai_markdown(fb), "ai_status": "fallback"}


def generate_sleep_advice(
    prompt: str, cache_key: str = None, use_cache: bool = True, language: str = "uk"
) -> str:
    result = generate_sleep_advice_with_status(
        prompt=prompt, cache_key=cache_key, use_cache=use_cache, language=language
    )
    return result["text"]

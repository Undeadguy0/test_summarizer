"""
Точка входа сервера: FastAPI-приложение.

POST /api/summarize — единственная ручка приложения. Клиент сюда отправляет
транскрипт, сервер отправляет его модели и возвращает резюме с задачами.
API-ключ живёт только в переменных окружения.

Этот же файл — entrypoint для Vercel (Python-функция api/index.py).
Локально: uvicorn api.index:app --reload --port 8000
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from api import errors
from api.config import get_settings
from api.errors import ApiError
from api.rate_limit import check_rate_limit, client_ip
from api.summarize import summarize

logger = logging.getLogger("konspekt")

app = FastAPI(title="Конспект", docs_url=None, redoc_url=None, openapi_url=None)

# Максимальный размер тела запроса, байт (лимит текста — 30 000 символов).
MAX_BODY_BYTES = 256 * 1024

# Собранный фронтенд (frontend/dist). На Vercel статику отдаёт CDN,
# а локально её можно раздавать прямо отсюда одним процессом.
DIST_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"


def _error_response(error: ApiError) -> JSONResponse:
    headers = {}
    if error.retry_after_seconds is not None:
        headers["Retry-After"] = str(error.retry_after_seconds)
    return JSONResponse(error.payload(), status_code=error.status, headers=headers)


@app.exception_handler(ApiError)
async def _api_error_handler(_: Request, error: ApiError) -> JSONResponse:
    return _error_response(error)


@app.get("/api/health")
async def health() -> dict:
    settings = get_settings()
    return {"ok": True, "demo": settings.is_demo, "model": "demo" if settings.is_demo else settings.model}


async def _read_text(request: Request) -> str:
    settings = get_settings()

    # Тело читаем с ограничением по размеру: иначе огромный POST целиком
    # материализуется в памяти до того, как сработает проверка длины текста.
    content_length = request.headers.get("content-length")
    if content_length and content_length.isdigit() and int(content_length) > MAX_BODY_BYTES:
        raise errors.text_too_long(settings.max_text_chars)

    raw = await request.body()
    if len(raw) > MAX_BODY_BYTES:
        raise errors.text_too_long(settings.max_text_chars)

    try:
        body = json.loads(raw)
    except ValueError:
        raise errors.bad_request("Ожидался JSON с полем text.")

    if not isinstance(body, dict):
        raise errors.bad_request("Ожидался JSON-объект с полем text.")

    text = body.get("text")
    text = text if isinstance(text, str) else ""
    if not text.strip():
        raise errors.empty_text()
    if len(text) > settings.max_text_chars:
        raise errors.text_too_long(settings.max_text_chars)
    return text


@app.post("/api/summarize")
async def summarize_endpoint(request: Request) -> JSONResponse:
    try:
        text = await _read_text(request)
        settings = get_settings()

        # Rate-limit считаем только по реальным запросам к модели: опечатка или
        # битый JSON не должны съедать квоту пользователя.
        limit = check_rate_limit(client_ip(request), settings.rate_limit_max, settings.rate_limit_window_ms)
        if not limit.allowed:
            return _error_response(errors.rate_limited(limit.retry_after_seconds))

        result = await summarize(text)
        return JSONResponse(
            result,
            headers={"Cache-Control": "no-store", "X-RateLimit-Remaining": str(limit.remaining)},
        )
    except ApiError as error:
        return _error_response(error)
    except Exception:
        logger.exception("[summarize] unexpected error")
        return JSONResponse(
            {
                "error": {
                    "code": "provider_error",
                    "message": "Что-то пошло не так на сервере. Текст остался в поле — попробуйте ещё раз.",
                }
            },
            status_code=500,
        )


# Если rewrite на Vercel подменит путь на /api/index, запрос всё равно
# должен попасть в ту же ручку.
app.add_api_route("/api/index", summarize_endpoint, methods=["POST"], include_in_schema=False)
app.add_api_route("/api/index.py", summarize_endpoint, methods=["POST"], include_in_schema=False)


if DIST_DIR.is_dir():
    assets = DIST_DIR / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa(full_path: str):
        candidate = (DIST_DIR / full_path).resolve()
        if full_path and candidate.is_file() and DIST_DIR.resolve() in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(DIST_DIR / "index.html")

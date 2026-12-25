"""
Клиент OpenRouter.

OpenRouter — единый OpenAI-совместимый шлюз: запрос уходит на
POST /api/v1/chat/completions с response_format: json_schema, поэтому
модель возвращает строгий JSON, а не «JSON внутри текста».
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from dataclasses import dataclass

import httpx

from api import errors
from api.config import Settings, get_settings
from api.errors import ApiError
from api.llm.prompt import SYSTEM_PROMPT, build_user_prompt
from api.llm.schema import MEETING_JSON_SCHEMA, ModelResponse

logger = logging.getLogger("konspekt.openrouter")

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

# Ошибки, при которых повторный запрос имеет смысл.
_RETRYABLE_CODES = {"provider_error", "invalid_response"}


@dataclass
class LlmResult:
    data: ModelResponse
    model: str
    provider: str
    demo: bool
    usage: dict | None


def _header_safe(value: str) -> str:
    """Значение HTTP-заголовка должно быть ASCII: кириллица недопустима."""
    cleaned = re.sub(r"[^\x20-\x7E]", "", value).strip()
    return cleaned or "Konspekt"


def _provider_message(response: httpx.Response) -> str:
    try:
        body = response.json()
        message = (body.get("error") or {}).get("message")
        if isinstance(message, str) and message:
            return message
    except Exception:
        pass
    return f"Провайдер ответил статусом {response.status_code}."


_FENCE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.S)


def _strip_fences(content: str) -> str:
    """Некоторые модели всё же оборачивают JSON в markdown-блок — снимаем обёртку."""
    match = _FENCE.fullmatch(content.strip())
    return match.group(1) if match else content.strip()


def _extract_content(payload: dict) -> str | None:
    choices = payload.get("choices") or []
    if not choices:
        return None
    message = choices[0].get("message") or {}
    content = message.get("content")
    if isinstance(content, str):
        return content
    # Редкий вариант: content — список частей [{"type": "text", "text": "..."}].
    if isinstance(content, list):
        parts = [p.get("text", "") for p in content if isinstance(p, dict)]
        return "".join(parts) or None
    return None


async def _request_once(client: httpx.AsyncClient, transcript: str, settings: Settings) -> dict:
    body = {
        "model": settings.model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": build_user_prompt(transcript)},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "meeting_summary", "strict": True, "schema": MEETING_JSON_SCHEMA},
        },
        "temperature": 0.1,
        "max_tokens": settings.max_tokens,
        # Маршрутизация только к провайдерам, которые умеют json_schema:
        # иначе шлюз может отдать пустой content.
        "provider": {"require_parameters": True, "allow_fallbacks": True},
    }
    try:
        response = await client.post(
            OPENROUTER_URL,
            json=body,
            timeout=settings.timeout_s,
            headers={
                "Authorization": f"Bearer {settings.api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": settings.app_url,
                "X-Title": _header_safe(settings.app_title),
            },
        )
    except httpx.TimeoutException as exc:
        raise errors.provider_timeout() from exc
    except httpx.HTTPError as exc:
        raise errors.provider_error(
            "Не удалось связаться с моделью. Проверьте соединение и попробуйте ещё раз."
        ) from exc

    if response.status_code >= 400:
        # Детали провайдера не показываем пользователю — только в лог сервера.
        logger.error(
            "[openrouter] status=%s model=%s details=%s",
            response.status_code,
            settings.model,
            _provider_message(response),
        )
        if response.status_code in (401, 403):
            raise errors.not_configured()
        if response.status_code == 402:
            raise errors.provider_no_credits()
        if response.status_code == 429:
            raise errors.provider_rate_limited()
        raise errors.provider_error("Модель вернула ошибку. Попробуйте ещё раз через минуту.")

    try:
        payload = response.json()
    except ValueError as exc:
        raise errors.invalid_response() from exc
    if not isinstance(payload, dict):
        raise errors.invalid_response()

    # OpenRouter иногда отвечает 200, а ошибку кладёт в тело ответа.
    embedded = payload.get("error")
    if isinstance(embedded, dict) and not payload.get("choices"):
        code = embedded.get("code")
        logger.error("[openrouter] embedded error code=%s message=%s", code, embedded.get("message"))
        if code in (402, "402"):
            raise errors.provider_no_credits()
        if code in (401, 403, "401", "403"):
            raise errors.not_configured()
        if code in (429, "429"):
            raise errors.provider_rate_limited()
        raise errors.provider_error("Модель вернула ошибку. Попробуйте ещё раз через минуту.")
    return payload


def _parse_model_json(content: str) -> ModelResponse:
    try:
        parsed = json.loads(_strip_fences(content))
    except ValueError as exc:
        raise errors.invalid_response() from exc
    if not isinstance(parsed, dict):
        raise errors.invalid_response()
    try:
        return ModelResponse.model_validate(parsed)
    except Exception as exc:  # pydantic.ValidationError
        raise errors.invalid_response() from exc


async def call_model(transcript: str, client: httpx.AsyncClient | None = None) -> LlmResult:
    """
    Вызов модели с одной повторной попыткой: у шлюза бывают кратковременные
    сбои, а повтор почти всегда дешевле, чем «у пользователя ошибка».
    Повторяются только сетевые сбои провайдера и мусорный ответ, но не таймаут,
    402, 429 и неверный ключ.
    """
    settings = get_settings()
    if not settings.api_key:
        raise errors.not_configured()

    owns_client = client is None
    client = client or httpx.AsyncClient()
    try:
        last_error: ApiError | None = None
        for attempt in (1, 2):
            try:
                payload = await _request_once(client, transcript, settings)
                content = _extract_content(payload)
                if not content:
                    raise errors.invalid_response()
                data = _parse_model_json(content)
                usage = payload.get("usage")
                return LlmResult(
                    data=data,
                    model=payload.get("model") or settings.model,
                    provider=payload.get("provider") or "openrouter",
                    demo=False,
                    usage={
                        "promptTokens": usage.get("prompt_tokens", 0) or 0,
                        "completionTokens": usage.get("completion_tokens", 0) or 0,
                        "totalTokens": usage.get("total_tokens", 0) or 0,
                    }
                    if isinstance(usage, dict)
                    else None,
                )
            except ApiError as error:
                last_error = error
                if attempt == 2 or error.code not in _RETRYABLE_CODES or not error.retryable:
                    raise
                await asyncio.sleep(0.7 * attempt)
        assert last_error is not None
        raise last_error
    finally:
        if owns_client:
            await client.aclose()

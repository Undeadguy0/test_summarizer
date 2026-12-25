"""
Единый формат ошибок API.

Клиент по полю `code` показывает понятный текст, поэтому коды — часть
контракта и не должны меняться молча. Ответ об ошибке всегда имеет вид:
{"error": {"code": "...", "message": "..."}}
"""

from __future__ import annotations


class ApiError(Exception):
    """Ошибка, которую можно безопасно показать пользователю."""

    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        retry_after_seconds: int | None = None,
        retryable: bool = True,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.retry_after_seconds = retry_after_seconds
        # Имеет ли смысл повторить запрос к модели (429 от провайдера — нет).
        self.retryable = retryable

    def payload(self) -> dict:
        return {"error": {"code": self.code, "message": self.message}}


def empty_text() -> ApiError:
    return ApiError(
        400,
        "empty_text",
        "Вставьте текст встречи или прикрепите файл .txt, .md, .srt, .vtt",
    )


def text_too_long(limit: int) -> ApiError:
    pretty = f"{limit:,}".replace(",", " ")
    return ApiError(
        413,
        "text_too_long",
        f"Текст длиннее {pretty} символов. Разбейте встречу на части.",
    )


def rate_limited(retry_after_seconds: int) -> ApiError:
    return ApiError(
        429,
        "rate_limited",
        "Слишком много запросов подряд. Подождите минуту и попробуйте ещё раз.",
        retry_after_seconds,
    )


def provider_error(message: str) -> ApiError:
    return ApiError(502, "provider_error", message)


def provider_timeout() -> ApiError:
    return ApiError(
        504,
        "provider_timeout",
        "Модель не ответила вовремя. Текст остался в поле — попробуйте ещё раз.",
    )


def provider_no_credits() -> ApiError:
    return ApiError(
        502,
        "provider_no_credits",
        "Закончился баланс или лимит запросов к модели. Сервис временно недоступен — попробуйте позже.",
    )


def provider_rate_limited() -> ApiError:
    return ApiError(
        502,
        "provider_error",
        "Модель сейчас перегружена или исчерпан лимит запросов к ней. Попробуйте ещё раз через минуту.",
        retryable=False,
    )


def invalid_response() -> ApiError:
    return ApiError(
        502,
        "invalid_response",
        "Модель вернула ответ в неожиданном формате. Попробуйте ещё раз.",
    )


def not_configured() -> ApiError:
    return ApiError(
        503,
        "not_configured",
        "Сервер не настроен: ключ OPENROUTER_API_KEY отсутствует или недействителен.",
    )


def bad_request(message: str = "Некорректный запрос.") -> ApiError:
    return ApiError(400, "bad_request", message)

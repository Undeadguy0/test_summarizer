"""
Конфигурация приложения.

Всё, что приходит из окружения, читается здесь и только здесь — чтобы
остальной код не трогал os.environ напрямую.

Значения читаются при каждом обращении (а не один раз при импорте):
так тесты могут подменять переменные окружения через monkeypatch,
а на Vercel изменение переменной подхватывается без правки кода.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# Корень репозитория: api/config.py -> api/ -> корень.
ROOT_DIR = Path(__file__).resolve().parent.parent

# Локально удобно хранить ключ в .env.local.
# override=False: уже заданные переменные окружения (например, на Vercel)
# имеют приоритет над файлами. Сами файлы .env* в git не попадают.
load_dotenv(ROOT_DIR / ".env.local", override=False)
load_dotenv(ROOT_DIR / ".env", override=False)

DEFAULT_MODEL = "deepseek/deepseek-v4-pro-0813"


def _num(name: str, fallback: float) -> float:
    raw = os.environ.get(name)
    if not raw:
        return fallback
    try:
        parsed = float(raw)
    except ValueError:
        return fallback
    return parsed if parsed > 0 else fallback


def _flag(name: str) -> bool:
    raw = os.environ.get(name, "").strip().lower()
    return raw in {"1", "true", "yes", "on"}


class Settings:
    """Снимок настроек. Создавайте через get_settings()."""

    def __init__(self) -> None:
        # Ключ OpenRouter. Живёт только на сервере.
        self.api_key: str = os.environ.get("OPENROUTER_API_KEY", "").strip()
        # ID модели в формате OpenRouter (vendor/model).
        self.model: str = os.environ.get("OPENROUTER_MODEL", "").strip() or DEFAULT_MODEL
        # Заголовки атрибуции приложения в кабинете OpenRouter.
        self.app_url: str = os.environ.get("APP_URL", "").strip() or "https://konspekt.app"
        self.app_title: str = os.environ.get("APP_TITLE", "").strip() or "Konspekt"
        # Таймаут запроса к провайдеру, секунды (в env задаётся в миллисекундах).
        self.timeout_s: float = _num("LLM_TIMEOUT_MS", 45_000) / 1000
        # Лимит max_tokens у провайдера.
        self.max_tokens: int = int(_num("LLM_MAX_TOKENS", 2_000))
        # Максимальная длина транскрипта, символов.
        self.max_text_chars: int = int(_num("MAX_TEXT_CHARS", 30_000))
        # Окно rate-limit, мс, и число запросов с одного IP за окно.
        self.rate_limit_window_ms: int = int(_num("RATE_LIMIT_WINDOW_MS", 10 * 60_000))
        self.rate_limit_max: int = int(_num("RATE_LIMIT_MAX", 8))
        # Демо-режим: отдавать заготовленный ответ без обращения к модели.
        self.demo_mode: bool = _flag("DEMO_MODE")

    @property
    def has_real_provider(self) -> bool:
        return len(self.api_key) > 0

    @property
    def is_demo(self) -> bool:
        """Демо включается явно (DEMO_MODE=true) или автоматически, если ключа нет."""
        return self.demo_mode or not self.has_real_provider


def get_settings() -> Settings:
    return Settings()

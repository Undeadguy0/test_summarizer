"""
Контракт ответа модели.

Есть две схемы:
 - MEETING_JSON_SCHEMA — уходит провайдеру как Structured Output
   (OpenAI-совместимый response_format: json_schema, strict);
 - ModelResponse (Pydantic) — проверяет то, что реально пришло.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict

MEETING_JSON_SCHEMA: dict = {
    "type": "object",
    "properties": {
        "summary": {
            "type": "string",
            "description": "Краткое резюме встречи: о чём договорились, 1–3 предложения.",
        },
        "highlights": {
            "type": "array",
            "description": "2–5 ключевых тезисов встречи, каждый — одна законченная мысль.",
            "items": {"type": "string"},
        },
        "tasks": {
            "type": "array",
            "description": "Задачи и поручения, зафиксированные на встрече.",
            "items": {
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "Что нужно сделать, глагол в начале: «Подготовить макет».",
                    },
                    "assignee": {
                        "type": ["string", "null"],
                        "description": "Имя ответственного, если его явно назвали. Иначе null.",
                    },
                    "deadline": {
                        "type": ["string", "null"],
                        "description": "Срок именно этой задачи так, как он прозвучал в транскрипте. Иначе null.",
                    },
                    "evidence": {
                        "type": "string",
                        "description": "Дословный фрагмент транскрипта, где зафиксирована эта задача.",
                    },
                },
                "required": ["title", "assignee", "deadline", "evidence"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["summary", "highlights", "tasks"],
    "additionalProperties": False,
}


class RawTaskModel(BaseModel):
    """Задача в том виде, в каком её вернула модель. Все поля необязательны:
    модель иногда пропускает ключ, и из-за этого не стоит ронять весь ответ."""

    model_config = ConfigDict(extra="ignore")

    title: str | None = None
    assignee: str | None = None
    deadline: str | None = None
    evidence: str | None = None


class ModelResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    summary: str | None = None
    highlights: list[str] | None = None
    tasks: list[RawTaskModel] | None = None

"""
Демо-режим.

Используется, когда на сервере не задан OPENROUTER_API_KEY (или включён
DEMO_MODE). Ответ заведомо демонстрационный — это контрольный пример из ТЗ,
и клиент честно показывает об этом плашку, чтобы никого не вводить в заблуждение.
"""

from __future__ import annotations

from api.llm.schema import ModelResponse, RawTaskModel

DEMO_SUMMARY = (
    "Команда договорилась выпустить первую версию в пятницу. "
    "Аня подготовит макет, Борис проверит форму."
)

DEMO_HIGHLIGHTS = [
    "Договорились выпустить первую версию в пятницу.",
    "Аня подготовит макет.",
    "Борис проверит форму.",
]


def demo_result() -> ModelResponse:
    return ModelResponse(
        summary=DEMO_SUMMARY,
        highlights=list(DEMO_HIGHLIGHTS),
        tasks=[
            RawTaskModel(title="Подготовить макет", assignee="Аня", deadline=None, evidence=""),
            RawTaskModel(title="Проверить форму", assignee="Борис", deadline=None, evidence=""),
        ],
    )

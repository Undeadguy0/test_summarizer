"""
Оркестрация разбора встречи: модель → проверка по транскрипту → ответ клиенту.
"""

from __future__ import annotations

import re
import time

from api.config import get_settings
from api.grounding import RawTask, ground_tasks
from api.llm.demo import demo_result
from api.llm.openrouter import call_model

MAX_SUMMARY_CHARS = 2_000
MAX_HIGHLIGHT_CHARS = 400
MAX_HIGHLIGHTS = 6
MAX_TITLE_CHARS = 300
MAX_TASKS = 30


def _tidy(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


async def summarize(transcript: str) -> dict:
    started = time.monotonic()
    settings = get_settings()

    def elapsed_ms() -> int:
        return int((time.monotonic() - started) * 1000)

    if settings.is_demo:
        demo = demo_result()
        return {
            "summary": (demo.summary or "").strip(),
            "highlights": [h for h in (_tidy(x) for x in demo.highlights or []) if h],
            "tasks": [
                {
                    "title": (t.title or "").strip(),
                    "assignee": (t.assignee or "").strip() or None,
                    "deadline": (t.deadline or "").strip() or None,
                }
                for t in demo.tasks or []
            ],
            "meta": {
                "model": "demo",
                "provider": "demo",
                "demo": True,
                "durationMs": elapsed_ms(),
                "usage": None,
                "grounding": None,
            },
        }

    llm = await call_model(transcript)

    raw_tasks = [
        RawTask(
            title=(t.title or "").strip()[:MAX_TITLE_CHARS],
            assignee=(t.assignee or "").strip() or None,
            deadline=(t.deadline or "").strip() or None,
            evidence=t.evidence or "",
        )
        for t in (llm.data.tasks or [])[:MAX_TASKS]
    ]
    tasks, report = ground_tasks(raw_tasks, transcript)

    highlights: list[str] = []
    for item in llm.data.highlights or []:
        item = _tidy(item)
        if not item:
            continue
        if len(item) > MAX_HIGHLIGHT_CHARS:
            item = item[: MAX_HIGHLIGHT_CHARS - 1].rstrip() + "…"
        highlights.append(item)
        if len(highlights) == MAX_HIGHLIGHTS:
            break

    return {
        "summary": _tidy(llm.data.summary or "")[:MAX_SUMMARY_CHARS],
        "highlights": highlights,
        "tasks": [task.as_dict() for task in tasks],
        "meta": {
            "model": llm.model,
            "provider": llm.provider,
            "demo": llm.demo,
            "durationMs": elapsed_ms(),
            "usage": llm.usage,
            "grounding": report.as_dict(),
        },
    }

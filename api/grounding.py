"""
Серверная проверка ответа модели («grounding»).

Модель — не источник истины: она предлагает черновик, а сервер сверяет его
с транскриптом. Это гарантирует два требования ТЗ:

 1) задача не выдумана — у неё есть дословная цитата из транскрипта;
 2) ответственный и срок не додуманы — они подтверждаются той же цитатой.

Отдельно ловится главная ловушка из ТЗ: общий срок релиза не должен
«наезжать» на отдельные задачи, чей собственный срок не называли.

"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from api.text import (
    contains_all_tokens,
    content_words,
    date_tokens,
    normalize_text,
    split_clauses,
    tokenize,
    words_match,
)


@dataclass
class RawTask:
    title: str
    assignee: str | None
    deadline: str | None
    evidence: str


@dataclass
class GroundedTask:
    title: str
    assignee: str | None
    deadline: str | None

    def as_dict(self) -> dict:
        return {"title": self.title, "assignee": self.assignee, "deadline": self.deadline}


@dataclass
class GroundingReport:
    tasks_in: int = 0
    tasks_kept: int = 0
    tasks_dropped: int = 0
    assignees_dropped: int = 0
    deadlines_dropped: int = 0
    dropped_task_titles: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        # Имена в camelCase
        return {
            "tasksIn": self.tasks_in,
            "tasksKept": self.tasks_kept,
            "tasksDropped": self.tasks_dropped,
            "assigneesDropped": self.assignees_dropped,
            "deadlinesDropped": self.deadlines_dropped,
            "droppedTaskTitles": self.dropped_task_titles,
        }


# Слова, которые называют не конкретного человека, а всех сразу.
_GENERIC_ACTORS = {
    "команда", "все", "мы", "вы", "никто", "все участники", "участники",
    "группа", "каждый", "специалисты", "разработчики", "отдел", "команда разработки",
}

# Фразы про общие события: их сроки не принадлежат отдельным задачам.
_MILESTONE = re.compile(r"релиз|выпуск|выпуст|выкат|запуск|запуст|запуска|демо|показ|презентац|демонстрац|деплой", re.I)


def _is_generic_actor(assignee: str) -> bool:
    words = tokenize(assignee)
    if not words:
        return True
    return all(word in _GENERIC_ACTORS for word in words)


def _actor_tokens(assignee: str) -> list[str]:
    """Имя человека (первое слово) — для сверки с цитатой."""
    return tokenize(assignee)[:1]


def is_verbatim(fragment: str, transcript: str) -> bool:
    """Дословно ли фрагмент присутствует в транскрипте."""
    normalized = normalize_text(fragment)
    if not normalized:
        return False
    return normalized in normalize_text(transcript)


def is_title_grounded(title: str, transcript: str) -> bool:
    """
    Подтверждён ли заголовок задачи самим транскриптом.

    Цитата может быть настоящей, а заголовок — придуманным («Провести нагрузочный
    тест» со ссылкой на чужую реплику). Поэтому заголовок дополнительно сверяется
    со всем текстом встречи: минимум половина значимых слов должна в нём встречаться.
    """
    words = content_words(title)
    if not words:
        return True
    haystack = tokenize(transcript)
    matched = [w for w in words if any(words_match(c, w) for c in haystack)]
    if not matched:
        return False
    return len(matched) / len(words) >= 0.5


def _pick_task_clause(
    clauses: list[str], title: str, assignee: str | None
) -> tuple[int, int] | None:
    """
    Находит в цитате фразу, к которой относится задача: ту, где больше всего
    совпадают значимые слова заголовка и имя ответственного.
    Возвращает (индекс фразы, счёт) или None.
    """
    wanted = content_words(title) + (_actor_tokens(assignee) if assignee else [])
    if not wanted:
        return None
    best: tuple[int, int] | None = None
    for index, clause in enumerate(clauses):
        haystack = tokenize(clause)
        score = sum(1 for word in wanted if any(words_match(c, word) for c in haystack))
        if best is None or score > best[1]:
            best = (index, score)
    return best if best and best[1] > 0 else None


def _mentioned_outside_milestone(transcript: str, tokens: list[str]) -> bool:
    """Упоминается ли дата где-то в транскрипте вне фраз про общее событие."""
    return any(
        contains_all_tokens(clause, tokens) and not _MILESTONE.search(clause)
        for clause in split_clauses(transcript)
    )


def verify_deadline(
    deadline: str,
    evidence: str,
    title: str,
    assignee: str | None,
    transcript: str,
) -> bool:
    """
    Проверяет срок задачи.

    Срок принимается, только если он назван в той же фразе, где зафиксирована
    задача. Если дата встречается в транскрипте лишь внутри фразы про общее
    событие (релиз, демо, показ) — это срок события, а не задачи.
    """
    tokens = date_tokens(deadline)

    if not tokens:
        # Не дату («в этом спринте») можно принять только если фраза звучит дословно.
        return normalize_text(deadline) in normalize_text(evidence)

    if not contains_all_tokens(evidence, tokens):
        return False

    clauses = split_clauses(evidence)
    picked = _pick_task_clause(clauses, title, assignee)

    if picked is not None:
        task_index = picked[0]
        if contains_all_tokens(clauses[task_index], tokens):
            return True

        others = [
            clause
            for i, clause in enumerate(clauses)
            if i != task_index and contains_all_tokens(clause, tokens)
        ]
        # Дата есть в цитате, но в другой фразе. Если эта фраза — не про общее
        # событие, срок остаётся: он назван рядом с задачей.
        if not others:
            return True
        if not any(_MILESTONE.search(clause) for clause in others):
            return True
        return _mentioned_outside_milestone(transcript, tokens)

    # Фразу с задачей в цитате опознать не удалось. Если вся цитата — про общее
    # событие (релиз, демо, показ), её дата принадлежит событию, а не задаче.
    if not all(_MILESTONE.search(clause) for clause in clauses):
        return True
    return _mentioned_outside_milestone(transcript, tokens)


# Метка спикера в начале строки транскрипта:
# «[02:58] Илья (бэкенд): ...», «00:12:34 Оля: ...», «Марина: ...»
_SPEAKER_PREFIX = re.compile(
    r"^\s*(?:(?:\[\s*)?\d{1,2}:\d{2}(?::\d{2})?(?:\s*\])?\s*)?([^:\n]{1,60}):"
)


def _speaker_matches_line(transcript: str, evidence: str, tokens: list[str]) -> bool:
    """
    Если в реплике вида «[02:58] Илья: ... Я реализую...» модель процитировала
    только обещание от первого лица без имени спикера, подтверждаем ответственного
    по метке спикера в начале той же строки транскрипта.
    """
    norm_evidence = normalize_text(evidence)
    if not norm_evidence:
        return False
    for line in transcript.splitlines():
        if norm_evidence not in normalize_text(line):
            continue
        match = _SPEAKER_PREFIX.match(line)
        if match and contains_all_tokens(match.group(1), tokens):
            return True
    return False


def verify_assignee(assignee: str, evidence: str, transcript: str | None = None) -> bool:
    """Проверяет ответственного: имя в цитате задачи или в метке спикера той же строки."""
    if _is_generic_actor(assignee):
        return False
    tokens = _actor_tokens(assignee)
    if not tokens:
        return False
    if contains_all_tokens(evidence, tokens):
        return True
    if transcript:
        return _speaker_matches_line(transcript, evidence, tokens)
    return False


def ground_tasks(
    raw_tasks: list[RawTask], transcript: str
) -> tuple[list[GroundedTask], GroundingReport]:
    """
    Приводит список задач от модели к безопасному виду.
    Задачи без дословной цитаты выбрасываются целиком, ответственные и сроки —
    по отдельности, если цитата их не подтверждает.
    """
    report = GroundingReport(tasks_in=len(raw_tasks))
    tasks: list[GroundedTask] = []

    for raw in raw_tasks:
        title = (raw.title or "").strip()
        if not title:
            report.tasks_dropped += 1
            continue

        evidence = (raw.evidence or "").strip()
        if not is_verbatim(evidence, transcript):
            # Нет дословного подтверждения — значит, задача придумана.
            report.tasks_dropped += 1
            report.dropped_task_titles.append(title)
            continue

        if not is_title_grounded(title, transcript):
            # Цитата настоящая, а заголовок — нет: значимых слов задачи во встрече нет.
            report.tasks_dropped += 1
            report.dropped_task_titles.append(title)
            continue

        assignee = (raw.assignee or "").strip() or None
        if assignee and not verify_assignee(assignee, evidence, transcript):
            report.assignees_dropped += 1
            assignee = None

        deadline = (raw.deadline or "").strip() or None
        if deadline and not verify_deadline(deadline, evidence, title, assignee, transcript):
            report.deadlines_dropped += 1
            deadline = None

        report.tasks_kept += 1
        tasks.append(GroundedTask(title, assignee, deadline))

    return tasks, report

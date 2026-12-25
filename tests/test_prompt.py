from api.llm.prompt import SYSTEM_PROMPT
from api.llm.schema import MEETING_JSON_SCHEMA


def test_prompt_forbids_moving_shared_deadline():
    assert "ОБЩИЙ СРОК СОБЫТИЯ НЕ ЯВЛЯЕТСЯ СРОКОМ ЗАДАЧИ" in SYSTEM_PROMPT


def test_prompt_contains_control_example():
    assert "Договорились выпустить первую версию в пятницу. Аня подготовит макет, Борис проверит форму." in SYSTEM_PROMPT
    assert "Аня подготовит макет" in SYSTEM_PROMPT
    assert "Борис проверит форму" in SYSTEM_PROMPT
    assert "Вешать «до пятницы» на их задачи нельзя" in SYSTEM_PROMPT


def test_prompt_requires_evidence():
    assert "EVIDENCE" in SYSTEM_PROMPT
    assert "НЕ ВЫДУМЫВАЙ ЗАДАЧИ" in SYSTEM_PROMPT
    assert "ОТВЕТСТВЕННЫЙ" in SYSTEM_PROMPT


def test_schema_top_level():
    assert MEETING_JSON_SCHEMA["required"] == ["summary", "highlights", "tasks"]
    assert MEETING_JSON_SCHEMA["additionalProperties"] is False


def test_schema_task_fields():
    task = MEETING_JSON_SCHEMA["properties"]["tasks"]["items"]
    assert task["required"] == ["title", "assignee", "deadline", "evidence"]
    assert task["additionalProperties"] is False
    assert task["properties"]["assignee"]["type"] == ["string", "null"]
    assert task["properties"]["deadline"]["type"] == ["string", "null"]

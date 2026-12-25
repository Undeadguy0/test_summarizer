"""Тесты HTTP-ручки POST /api/summarize через fastapi.testclient."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from api import summarize as summarize_module
from api.index import app
from api.llm import openrouter
from api.llm.openrouter import LlmResult
from api.llm.schema import ModelResponse
from conftest import TZ_CONTROL

client = TestClient(app)


def post(body, **kwargs):
    return client.post("/api/summarize", json=body, **kwargs)


def enable_provider(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "false")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")


def fake_model(payload: dict, calls: list | None = None):
    async def _fake(transcript, client=None):
        if calls is not None:
            calls.append(transcript)
        return LlmResult(ModelResponse.model_validate(payload), "test-model", "test", False, None)
    return _fake


# ---------- Демо-режим ----------

def test_demo_mode_returns_control_example():
    response = post({"text": TZ_CONTROL})
    data = response.json()
    assert response.status_code == 200
    assert data["meta"]["demo"] is True
    assert len(data["tasks"]) == 2
    assert all(t["deadline"] is None for t in data["tasks"])
    assert {t["assignee"] for t in data["tasks"]} == {"Аня", "Борис"}


def test_demo_mode_when_key_missing(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "false")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    response = post({"text": "Аня подготовит макет."})
    assert response.status_code == 200
    assert response.json()["meta"]["demo"] is True


def test_health():
    data = client.get("/api/health").json()
    assert data["ok"] is True and data["demo"] is True


# ---------- Валидация ----------

def test_empty_text():
    response = post({"text": "   \n  "})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "empty_text"


def test_missing_text_field():
    response = post({})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "empty_text"


def test_text_too_long():
    response = post({"text": "а" * 30_001})
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "text_too_long"


def test_exactly_limit_is_allowed():
    response = post({"text": "а" * 30_000})
    assert response.status_code == 200


def test_broken_json():
    response = client.post("/api/summarize", content=b"{oops", headers={"content-type": "application/json"})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "bad_request"


def test_json_null():
    response = client.post("/api/summarize", content=b"null", headers={"content-type": "application/json"})
    assert response.status_code == 400


def test_huge_body_rejected_before_parsing():
    response = client.post(
        "/api/summarize",
        content=json.dumps({"text": "a" * 300_000}),
        headers={"content-type": "application/json"},
    )
    assert response.status_code == 413


# ---------- Rate-limit ----------

def test_rate_limit_by_ip(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_MAX", "2")
    headers_a = {"x-forwarded-for": "203.0.113.10"}
    assert post({"text": "Аня подготовит макет."}, headers=headers_a).status_code == 200
    assert post({"text": "Аня подготовит макет."}, headers=headers_a).status_code == 200
    blocked = post({"text": "Аня подготовит макет."}, headers=headers_a)
    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "rate_limited"
    assert int(blocked.headers["Retry-After"]) > 0
    # Другой IP не затронут.
    assert post({"text": "Аня подготовит макет."}, headers={"x-forwarded-for": "203.0.113.11"}).status_code == 200


def test_invalid_requests_do_not_consume_quota(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_MAX", "1")
    headers = {"x-forwarded-for": "203.0.113.20"}
    assert post({"text": "  "}, headers=headers).status_code == 400
    assert post({"text": "Аня подготовит макет."}, headers=headers).status_code == 200


# ---------- Настоящий разбор с подменённой моделью ----------

def test_success_with_grounding(monkeypatch):
    enable_provider(monkeypatch)
    monkeypatch.setattr(summarize_module, "call_model", fake_model({
        "summary": "Команда договорилась выпустить первую версию в пятницу.",
        "highlights": ["Договорились выпустить первую версию в пятницу."],
        "tasks": [
            {"title": "Подготовить макет", "assignee": "Аня", "deadline": "в пятницу", "evidence": "Аня подготовит макет"},
            {"title": "Проверить форму", "assignee": "Борис", "deadline": "до пятницы", "evidence": "Борис проверит форму"},
        ],
    }))
    response = post({"text": TZ_CONTROL})
    data = response.json()
    assert response.status_code == 200
    assert data["meta"]["demo"] is False
    assert data["summary"].startswith("Команда договорилась")
    # Контрольный пример ТЗ: «пятница» не переносится на задачи.
    assert [t["deadline"] for t in data["tasks"]] == [None, None]
    assert [t["assignee"] for t in data["tasks"]] == ["Аня", "Борис"]
    assert data["meta"]["grounding"]["deadlinesDropped"] == 2


def test_no_tasks_found(monkeypatch):
    enable_provider(monkeypatch)
    monkeypatch.setattr(summarize_module, "call_model", fake_model({
        "summary": "Обсудили погоду.",
        "highlights": [],
        "tasks": [],
    }))
    data = post({"text": "Сегодня хорошая погода, просто поболтали."}).json()
    assert data["tasks"] == []
    assert data["summary"] == "Обсудили погоду."


def test_invented_task_is_dropped(monkeypatch):
    enable_provider(monkeypatch)
    monkeypatch.setattr(summarize_module, "call_model", fake_model({
        "summary": "…",
        "highlights": [],
        "tasks": [{"title": "Купить сервер", "assignee": None, "deadline": None, "evidence": "Купим сервер завтра"}],
    }))
    data = post({"text": TZ_CONTROL}).json()
    assert data["tasks"] == []


# ---------- Ошибки OpenRouter ----------

def mock_transport(monkeypatch, handler):
    """Подменяет HTTP-клиент OpenRouter на MockTransport."""
    real_client = httpx.AsyncClient

    def factory(*args, **kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        return real_client(*args, **kwargs)

    monkeypatch.setattr(openrouter.httpx, "AsyncClient", factory)

    async def no_sleep(_):
        return None

    monkeypatch.setattr(openrouter.asyncio, "sleep", no_sleep)


def completion(content: str) -> httpx.Response:
    return httpx.Response(200, json={
        "model": "deepseek/deepseek-v4-pro-0813",
        "provider": "DeepSeek",
        "choices": [{"message": {"content": content}}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
    })


def test_provider_success_through_http(monkeypatch):
    enable_provider(monkeypatch)
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["auth"] = request.headers.get("authorization")
        seen["body"] = json.loads(request.content)
        return completion(json.dumps({
            "summary": "Команда договорилась выпустить первую версию в пятницу.",
            "highlights": ["Релиз в пятницу"],
            "tasks": [
                {"title": "Подготовить макет", "assignee": "Аня", "deadline": "в пятницу", "evidence": "Аня подготовит макет"},
                {"title": "Проверить форму", "assignee": "Борис", "deadline": None, "evidence": "Борис проверит форму"},
            ],
        }, ensure_ascii=False))

    mock_transport(monkeypatch, handler)
    data = post({"text": TZ_CONTROL}).json()
    assert seen["auth"] == "Bearer test-key"
    assert seen["body"]["model"] == "deepseek/deepseek-v4-pro-0813"
    assert seen["body"]["response_format"]["type"] == "json_schema"
    assert data["tasks"][0]["deadline"] is None
    assert data["meta"]["usage"]["totalTokens"] == 15


def test_custom_model_from_env(monkeypatch):
    enable_provider(monkeypatch)
    monkeypatch.setenv("OPENROUTER_MODEL", "openai/gpt-test")
    seen = {}

    def handler(request):
        seen["model"] = json.loads(request.content)["model"]
        return completion('{"summary": "ok", "highlights": [], "tasks": []}')

    mock_transport(monkeypatch, handler)
    assert post({"text": TZ_CONTROL}).status_code == 200
    assert seen["model"] == "openai/gpt-test"


@pytest.mark.parametrize("status,code,fragment", [
    (402, "provider_no_credits", "баланс"),
    (429, "provider_error", "лимит"),
    (401, "not_configured", "OPENROUTER_API_KEY"),
    (500, "provider_error", "ошибку"),
])
def test_provider_http_errors(monkeypatch, status, code, fragment):
    enable_provider(monkeypatch)
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(status, json={"error": {"message": "provider says no"}})

    mock_transport(monkeypatch, handler)
    response = post({"text": TZ_CONTROL})
    body = response.json()
    assert body["error"]["code"] == code
    assert fragment in body["error"]["message"]
    assert "provider says no" not in body["error"]["message"]
    # 402/429/401 не повторяются, 500 повторяется один раз.
    assert len(calls) == (2 if status == 500 else 1)


def test_provider_timeout(monkeypatch):
    enable_provider(monkeypatch)

    def handler(request):
        raise httpx.ReadTimeout("slow", request=request)

    mock_transport(monkeypatch, handler)
    response = post({"text": TZ_CONTROL})
    assert response.status_code == 504
    assert response.json()["error"]["code"] == "provider_timeout"


def test_network_error_is_retried_once(monkeypatch):
    enable_provider(monkeypatch)
    calls = []

    def handler(request):
        calls.append(1)
        if len(calls) == 1:
            raise httpx.ConnectError("down", request=request)
        return completion('{"summary": "ok", "highlights": [], "tasks": []}')

    mock_transport(monkeypatch, handler)
    response = post({"text": TZ_CONTROL})
    assert response.status_code == 200
    assert len(calls) == 2


def test_network_error_twice(monkeypatch):
    enable_provider(monkeypatch)

    def handler(request):
        raise httpx.ConnectError("down", request=request)

    mock_transport(monkeypatch, handler)
    response = post({"text": TZ_CONTROL})
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "provider_error"


GOOD = '{"summary": "ok", "highlights": [], "tasks": []}'


def test_invalid_json_from_model_then_retry(monkeypatch):
    enable_provider(monkeypatch)
    calls = []

    def handler(request):
        calls.append(1)
        return completion("это не json" if len(calls) == 1 else GOOD)

    mock_transport(monkeypatch, handler)
    assert post({"text": TZ_CONTROL}).status_code == 200
    assert len(calls) == 2


def test_invalid_json_from_model_twice(monkeypatch):
    enable_provider(monkeypatch)
    mock_transport(monkeypatch, lambda request: completion("это не json"))
    response = post({"text": TZ_CONTROL})
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "invalid_response"


def test_markdown_fenced_json_is_accepted(monkeypatch):
    enable_provider(monkeypatch)
    fenced = "```json\n" + GOOD + "\n```"
    mock_transport(monkeypatch, lambda request: completion(fenced))
    assert post({"text": TZ_CONTROL}).status_code == 200


def test_empty_content(monkeypatch):
    enable_provider(monkeypatch)
    mock_transport(monkeypatch, lambda request: completion(""))
    response = post({"text": TZ_CONTROL})
    assert response.json()["error"]["code"] == "invalid_response"


def test_embedded_402_in_200(monkeypatch):
    enable_provider(monkeypatch)
    mock_transport(monkeypatch, lambda request: httpx.Response(200, json={"error": {"code": 402, "message": "Insufficient credits"}}))
    response = post({"text": TZ_CONTROL})
    assert response.json()["error"]["code"] == "provider_no_credits"


def test_rewrite_alias_path(monkeypatch):
    response = client.post("/api/index", json={"text": TZ_CONTROL})
    assert response.status_code == 200

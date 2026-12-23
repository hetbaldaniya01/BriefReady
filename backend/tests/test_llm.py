import json

import httpx
import pytest

from app.ai.errors import AIResponseError, AIUnavailable
from app.ai.llm import ChatCompletionsClient, parse_ai_payload

VALID = json.dumps({"requirements": [{
    "title": "Budget", "category": "budget",
    "classification": "confirmed", "evidence_quotes": ["$5,000"],
}]})


def _client(handler, retries=2):
    return ChatCompletionsClient(
        api_key="test-key", base_url="https://llm.example/v1", model="test-model",
        retries=retries, backoff=0, transport=httpx.MockTransport(handler),
    )


def _ok():
    return httpx.Response(200, json={"choices": [{"message": {"content": VALID}}]})


def test_parses_plain_json():
    assert parse_ai_payload(VALID).requirements[0].title == "Budget"


def test_strips_code_fences():
    assert len(parse_ai_payload(f"```json\n{VALID}\n```").requirements) == 1


def test_rejects_non_json():
    with pytest.raises(AIResponseError, match="not valid JSON"):
        parse_ai_payload("Sure! Here are the requirements...")


def test_rejects_schema_violations():
    bad = json.dumps({"requirements": [{"title": "X", "category": "magic", "classification": "confirmed"}]})
    with pytest.raises(AIResponseError, match="schema"):
        parse_ai_payload(bad)


def test_retries_transient_errors_then_succeeds():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(503) if len(calls) < 3 else _ok()

    payload = _client(handler).extract("Budget is $5,000.")
    assert len(calls) == 3
    assert payload.requirements[0].title == "Budget"


def test_timeout_becomes_ai_unavailable():
    def handler(request):
        raise httpx.ReadTimeout("slow", request=request)

    with pytest.raises(AIUnavailable, match="timed out"):
        _client(handler, retries=1).extract("Budget is $5,000.")


def test_client_error_is_not_retried():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(401)

    with pytest.raises(AIUnavailable, match="401"):
        _client(handler).extract("Budget is $5,000.")
    assert len(calls) == 1

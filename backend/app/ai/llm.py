"""Client for an OpenAI-compatible chat endpoint, plus strict parsing of its reply."""

import json
import os
import re
import time
from typing import Optional

import httpx
from pydantic import ValidationError

from .errors import AIResponseError, AIUnavailable
from .schemas import AIPayload

SYSTEM_PROMPT = """You extract requirements from a client's project request.

Return only a JSON object of this shape, with no preamble and no code fences:
{"requirements": [{"title": string, "description": string,
  "category": one of deliverable, feature, functional, technical, constraint, deadline, responsibility, budget, acceptance, dependency,
  "classification": one of confirmed, unclear, missing, conflict,
  "evidence_quotes": [strings copied character-for-character from the request],
  "explanation": string, "confidence": number from 0 to 1}]}

Classification rules:
- confirmed: explicitly stated. Give one evidence quote.
- unclear: stated but ambiguous or unmeasurable. Quote the ambiguous phrase.
- conflict: two statements contradict each other. Put both statements in evidence_quotes.
- missing: not stated at all. Leave evidence_quotes empty and never guess a value.

Never invent information. Never paraphrase a quote."""

RETRYABLE_STATUS = {429, 500, 502, 503, 504}


def parse_ai_payload(raw: str) -> AIPayload:
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise AIResponseError(f"response is not valid JSON ({exc.msg})") from exc
    try:
        return AIPayload.model_validate(data)
    except ValidationError as exc:
        first = exc.errors()[0]
        location = ".".join(str(part) for part in first["loc"]) or "root"
        raise AIResponseError(f"response failed schema check at '{location}': {first['msg']}") from exc


def _message_content(response: httpx.Response) -> str:
    try:
        content = response.json()["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise AIResponseError("response did not contain a message") from exc
    if not isinstance(content, str):
        raise AIResponseError("response message was not text")
    return content


class ChatCompletionsClient:
    """Calls any OpenAI-compatible /chat/completions endpoint with timeouts and retries."""

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        timeout: float = 20.0,
        retries: int = 2,
        backoff: float = 1.0,
        transport: Optional[httpx.BaseTransport] = None,
    ):
        self._http = httpx.Client(
            base_url=base_url.rstrip("/"),
            timeout=timeout,
            transport=transport,
            headers={"Authorization": f"Bearer {api_key}"},
        )
        self._model = model
        self._retries = retries
        self._backoff = backoff

    @classmethod
    def from_env(cls) -> Optional["ChatCompletionsClient"]:
        api_key = os.environ.get("LLM_API_KEY")
        if not api_key:
            return None
        return cls(
            api_key=api_key,
            base_url=os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1"),
            model=os.environ.get("LLM_MODEL", "gpt-4o-mini"),
            timeout=float(os.environ.get("LLM_TIMEOUT_SECONDS", "20")),
        )

    def extract(self, source: str) -> AIPayload:
        body = {
            "model": self._model,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": source},
            ],
        }
        last_problem = "no response"
        for attempt in range(self._retries + 1):
            try:
                response = self._http.post("/chat/completions", json=body)
            except httpx.TimeoutException:
                last_problem = "the provider timed out"
            except httpx.HTTPError as exc:
                last_problem = f"the connection failed ({type(exc).__name__})"
            else:
                if response.status_code in RETRYABLE_STATUS:
                    last_problem = f"the provider returned HTTP {response.status_code}"
                elif response.status_code >= 400:
                    raise AIUnavailable(f"the provider returned HTTP {response.status_code}")
                else:
                    return parse_ai_payload(_message_content(response))
            if attempt < self._retries:
                time.sleep(self._backoff * (2 ** attempt))
        raise AIUnavailable(f"{last_problem} after {self._retries + 1} attempts")

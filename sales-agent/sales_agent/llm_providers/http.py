from __future__ import annotations

import json
import os
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen

from sales_agent.llm_providers.base import BaseLLMProvider, LLMProviderError


class GenericHTTPProvider(BaseLLMProvider):
    """Generic JSON-over-HTTP LLM provider placeholder.

    Expected response shape:
    - Text: {"text": "..."} or {"choices": [{"message": {"content": "..."}}]}
    - JSON: same as text, where content is a JSON object string, or {"json": {...}}
    """

    def __init__(self, endpoint: str, model: str, api_key_env: str, timeout_seconds: int = 30):
        self.endpoint = endpoint
        self.model = model
        self.api_key_env = api_key_env
        self.timeout_seconds = timeout_seconds

    def generate_text(self, prompt: str, context: dict[str, Any]) -> str:
        payload = self._post(prompt, context)
        if "text" in payload:
            return str(payload["text"])
        if "choices" in payload:
            return str(payload["choices"][0]["message"]["content"])
        raise LLMProviderError("HTTP provider response did not include text content.")

    def generate_json(self, prompt: str, context: dict[str, Any], schema: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = self._post(prompt, {**context, "schema": schema or {}})
        if isinstance(payload.get("json"), dict):
            return payload["json"]
        text = payload.get("text")
        if text is None and "choices" in payload:
            text = payload["choices"][0]["message"]["content"]
        if not isinstance(text, str):
            raise LLMProviderError("HTTP provider response did not include JSON content.")
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError as exc:
            raise LLMProviderError(f"HTTP provider returned non-JSON content: {exc}") from exc
        if not isinstance(parsed, dict):
            raise LLMProviderError("HTTP provider JSON content was not an object.")
        return parsed

    def _post(self, prompt: str, context: dict[str, Any]) -> dict[str, Any]:
        api_key = os.getenv(self.api_key_env)
        if not api_key:
            raise LLMProviderError(f"Missing API key environment variable: {self.api_key_env}")
        body = json.dumps({"model": self.model, "prompt": prompt, "context": context}, ensure_ascii=False).encode("utf-8")
        request = Request(
            self.endpoint,
            data=body,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                raw = response.read().decode("utf-8", errors="replace")
        except URLError as exc:
            raise LLMProviderError(f"HTTP provider request failed: {exc}") from exc
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise LLMProviderError(f"HTTP provider returned invalid JSON response: {exc}") from exc
        if not isinstance(parsed, dict):
            raise LLMProviderError("HTTP provider response was not a JSON object.")
        return parsed

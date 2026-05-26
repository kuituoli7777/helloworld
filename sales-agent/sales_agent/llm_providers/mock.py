from __future__ import annotations

from typing import Any

from sales_agent.llm_providers.base import BaseLLMProvider


class MockLLMProvider(BaseLLMProvider):
    """Deterministic provider for tests and local development."""

    def generate_text(self, prompt: str, context: dict[str, Any]) -> str:
        if "mock_text_response" in context:
            return str(context["mock_text_response"])
        return "Mock LLM text response."

    def generate_json(self, prompt: str, context: dict[str, Any], schema: dict[str, Any] | None = None) -> dict[str, Any]:
        if "mock_json_response" in context:
            response = context["mock_json_response"]
            if isinstance(response, dict):
                return response
            raise ValueError("Mock JSON response is not a JSON object.")

        task = context.get("task")
        if task == "product_research":
            return _mock_product_research(context)
        if task == "sales_copywriting":
            return _mock_copywriting(context)
        return {}


def _mock_product_research(context: dict[str, Any]) -> dict[str, Any]:
    # The actual deterministic extraction remains in the fallback extractor.
    # Returning an empty object intentionally lets the skill fallback fill data.
    return {}


def _mock_copywriting(context: dict[str, Any]) -> dict[str, Any]:
    # The template writer is the high-quality deterministic fallback.
    return {}

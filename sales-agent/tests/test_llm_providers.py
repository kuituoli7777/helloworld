import pytest

from sales_agent.llm_providers.base import BaseLLMProvider, LLMProviderError
from sales_agent.llm_providers.factory import create_llm_provider
from sales_agent.llm_providers.http import GenericHTTPProvider
from sales_agent.llm_providers.mock import MockLLMProvider
from sales_agent.schemas.config import LLMConfig


def test_mock_provider_can_run():
    provider = MockLLMProvider()

    assert provider.generate_text("hello", {}) == "Mock LLM text response."
    assert provider.generate_json("hello", {"mock_json_response": {"ok": True}}, {}) == {"ok": True}


def test_missing_api_key_falls_back_to_mock(monkeypatch):
    monkeypatch.delenv("MISSING_TEST_KEY", raising=False)

    provider = create_llm_provider(
        LLMConfig(provider="http", model="test", endpoint="https://example.com/llm", api_key_env="MISSING_TEST_KEY")
    )

    assert isinstance(provider, MockLLMProvider)


def test_http_provider_non_json_has_clear_error(monkeypatch):
    monkeypatch.setenv("TEST_LLM_KEY", "secret")

    class NonJsonHTTPProvider(GenericHTTPProvider):
        def _post(self, prompt, context):
            return {"text": "not json"}

    provider = NonJsonHTTPProvider("https://example.com/llm", "test", "TEST_LLM_KEY")

    with pytest.raises(LLMProviderError):
        provider.generate_json("return json", {}, {})


class BadJSONProvider(BaseLLMProvider):
    def generate_text(self, prompt, context):
        return "bad"

    def generate_json(self, prompt, context, schema=None):
        raise LLMProviderError("bad json")

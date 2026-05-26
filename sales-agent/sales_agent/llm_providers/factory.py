from __future__ import annotations

import os

from sales_agent.llm_providers.base import BaseLLMProvider
from sales_agent.llm_providers.http import GenericHTTPProvider
from sales_agent.llm_providers.mock import MockLLMProvider
from sales_agent.schemas.config import LLMConfig


def create_llm_provider(config: LLMConfig) -> BaseLLMProvider:
    if config.provider == "http":
        if config.endpoint and os.getenv(config.api_key_env):
            return GenericHTTPProvider(
                endpoint=config.endpoint,
                model=config.model,
                api_key_env=config.api_key_env,
                timeout_seconds=config.timeout_seconds,
            )
        return MockLLMProvider()
    return MockLLMProvider()

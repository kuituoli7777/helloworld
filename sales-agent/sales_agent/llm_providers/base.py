from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class LLMProviderError(RuntimeError):
    pass


class BaseLLMProvider(ABC):
    @abstractmethod
    def generate_text(self, prompt: str, context: dict[str, Any]) -> str:
        raise NotImplementedError

    @abstractmethod
    def generate_json(self, prompt: str, context: dict[str, Any], schema: dict[str, Any] | None = None) -> dict[str, Any]:
        raise NotImplementedError

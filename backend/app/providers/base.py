
from abc import ABC, abstractmethod
from typing import Any


class BaseLLMProvider(ABC):
    """Common interface for all LLM providers."""

    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    async def chat_completion(
        self,
        model: str,
        messages: list[dict[str, Any]],
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> dict[str, Any]:
        """Generate a chat completion."""
        raise NotImplementedError

    @abstractmethod
    async def health_check(self) -> bool:
        """Check whether the provider is reachable."""
        raise NotImplementedError

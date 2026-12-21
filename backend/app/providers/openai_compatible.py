
import httpx
from typing import Any

from app.providers.base import BaseLLMProvider


class OpenAICompatibleProvider(BaseLLMProvider):
    """
    Adapter for providers exposing the OpenAI chat completions API.

    Supports Ollama's OpenAI-compatible API and other compatible endpoints.
    """

    def __init__(
        self,
        name: str,
        base_url: str,
        api_key: str = "",
        timeout: float = 60.0,
    ):
        super().__init__(name)

        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}

        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        return headers

    async def chat_completion(
        self,
        model: str,
        messages: list[dict[str, Any]],
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> dict[str, Any]:

        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "stream": False,
        }

        if max_tokens is not None:
            payload["max_tokens"] = max_tokens

        async with httpx.AsyncClient(
            timeout=self.timeout
        ) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                json=payload,
                headers=self._headers(),
            )

            response.raise_for_status()
            return response.json()

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(
                timeout=5.0
            ) as client:
                response = await client.get(
                    self.base_url.replace("/v1", "")
                )

                return response.status_code < 500

        except httpx.HTTPError:
            return False


class OllamaProvider(OpenAICompatibleProvider):
    """Ollama using its OpenAI-compatible API endpoint."""

    def __init__(
        self,
        base_url: str = "http://localhost:11434/v1",
        timeout: float = 120.0,
    ):
        super().__init__(
            name="ollama",
            base_url=base_url,
            api_key="ollama",
            timeout=timeout,
        )

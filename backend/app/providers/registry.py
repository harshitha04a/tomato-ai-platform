
import os

from app.providers.base import BaseLLMProvider
from app.providers.openai_compatible import (
    OllamaProvider,
    OpenAICompatibleProvider,
)


class ProviderRegistry:

    def __init__(self):
        self.providers: dict[str, BaseLLMProvider] = {}
        self._load_from_environment()

    def _load_from_environment(self):
        # Local Ollama provider
        if os.getenv("OLLAMA_ENABLED", "false").lower() == "true":
            self.register(
                OllamaProvider(
                    base_url=os.getenv(
                        "OLLAMA_BASE_URL",
                        "http://localhost:11434/v1",
                    )
                )
            )

        # Another OpenAI-compatible provider.
        # Configure this only when you have a working endpoint.
        external_url = os.getenv("EXTERNAL_PROVIDER_BASE_URL")
        external_key = os.getenv("EXTERNAL_PROVIDER_API_KEY")

        if external_url and external_key:
            self.register(
                OpenAICompatibleProvider(
                    name="external",
                    base_url=external_url,
                    api_key=external_key,
                )
            )

    def register(self, provider: BaseLLMProvider):
        self.providers[provider.name] = provider

    def get(self, name: str) -> BaseLLMProvider | None:
        return self.providers.get(name)

    def list_providers(self) -> list[str]:
        return sorted(self.providers.keys())

    def resolve_model(self, model: str):
        """
        Expected model format:
        provider/model-name

        Example:
        ollama/llama3.2:3b
        external/model-name
        """
        if "/" not in model:
            return None, None

        provider_name, model_name = model.split("/", 1)

        return self.get(provider_name), model_name


provider_registry = ProviderRegistry()

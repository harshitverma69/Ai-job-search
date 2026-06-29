from abc import ABC, abstractmethod
from typing import Any

from app.core.config import get_settings


class AIProvider(ABC):
    @abstractmethod
    async def complete(self, prompt: str, system: str = "", **kwargs: Any) -> str:
        pass

    @abstractmethod
    async def embed(self, text: str) -> list[float]:
        pass


class OpenAIProvider(AIProvider):
    def __init__(self) -> None:
        settings = get_settings()
        self._model = settings.openai_model
        self._api_key = settings.openai_api_key

    async def complete(self, prompt: str, system: str = "", **kwargs: Any) -> str:
        if not self._api_key:
            return self._mock_response(prompt)
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=self._api_key)
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        response = await client.chat.completions.create(model=self._model, messages=messages, **kwargs)
        return response.choices[0].message.content or ""

    async def embed(self, text: str) -> list[float]:
        if not self._api_key:
            return [0.0] * 1536
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=self._api_key)
        response = await client.embeddings.create(model="text-embedding-3-small", input=text)
        return response.data[0].embedding

    def _mock_response(self, prompt: str) -> str:
        return f"[Mock AI Response] Processed request ({len(prompt)} chars). Configure OPENAI_API_KEY for live output."


class GeminiProvider(AIProvider):
    def __init__(self) -> None:
        settings = get_settings()
        self._model = settings.gemini_model
        self._api_key = settings.gemini_api_key

    async def complete(self, prompt: str, system: str = "", **kwargs: Any) -> str:
        if not self._api_key:
            return f"[Mock Gemini Response] {prompt[:100]}..."
        import google.generativeai as genai

        genai.configure(api_key=self._api_key)
        model = genai.GenerativeModel(self._model, system_instruction=system or None)
        response = await model.generate_content_async(prompt)
        return response.text or ""

    async def embed(self, text: str) -> list[float]:
        if not self._api_key:
            return [0.0] * 768
        import google.generativeai as genai

        genai.configure(api_key=self._api_key)
        result = genai.embed_content(model="models/text-embedding-004", content=text)
        return result["embedding"]


class AIProviderFactory:
    _providers: dict[str, type[AIProvider]] = {
        "openai": OpenAIProvider,
        "gemini": GeminiProvider,
    }

    @classmethod
    def create(cls, provider: str | None = None) -> AIProvider:
        settings = get_settings()
        name = provider or settings.ai_default_provider
        provider_cls = cls._providers.get(name, OpenAIProvider)
        return provider_cls()

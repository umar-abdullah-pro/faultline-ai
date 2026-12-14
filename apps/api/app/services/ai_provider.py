from abc import ABC, abstractmethod
from typing import Any

import httpx

from app.core.config import settings


class AIProviderError(Exception):
    """Raised when an AI provider call fails, times out, or is misconfigured."""


class AIProvider(ABC):
    """Vendor-agnostic LLM provider interface for structured JSON generation."""

    @abstractmethod
    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        """Send prompts to the LLM and return raw JSON text."""


class GeminiProvider(AIProvider):
    """Google Gemini REST API adapter."""

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-3.5-flash-lite",
        timeout_seconds: float = 45.0,
        client: httpx.Client | None = None,
    ) -> None:
        if not api_key.strip():
            raise AIProviderError("GEMINI_API_KEY is not configured.")
        self.api_key = api_key.strip()
        self.model = model
        self.timeout_seconds = timeout_seconds
        self._client = client

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent"
        )
        payload: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": 0.2,
            },
        }
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key,
        }

        try:
            if self._client is not None:
                response = self._client.post(
                    url, json=payload, headers=headers, timeout=self.timeout_seconds
                )
            else:
                with httpx.Client(timeout=self.timeout_seconds) as client:
                    response = client.post(url, json=payload, headers=headers)
        except httpx.TimeoutException as exc:
            raise AIProviderError("Gemini provider request timed out.") from exc
        except httpx.HTTPError as exc:
            raise AIProviderError("Gemini provider network error occurred.") from exc

        if response.status_code in (401, 403):
            raise AIProviderError("Gemini provider authentication failed.")
        if response.status_code >= 400:
            err_msg = ""
            try:
                err_msg = response.json().get("error", {}).get("message", "")
            except ValueError:
                err_msg = ""
            detail = f" ({err_msg})" if err_msg else ""
            raise AIProviderError(
                f"Gemini provider returned HTTP {response.status_code}{detail}."
            )

        try:
            data = response.json()
            parts = data["candidates"][0]["content"]["parts"]
            text = next(
                (
                    part["text"]
                    for part in parts
                    if isinstance(part, dict)
                    and not part.get("thought")
                    and isinstance(part.get("text"), str)
                ),
                "",
            )
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise AIProviderError("Gemini provider returned an unexpected payload.") from exc

        if not isinstance(text, str) or not text.strip():
            raise AIProviderError("Gemini provider returned an empty response.")
        return text


class OpenAIProvider(AIProvider):
    """OpenAI Chat Completions REST API adapter."""

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o-mini",
        timeout_seconds: float = 45.0,
        client: httpx.Client | None = None,
    ) -> None:
        if not api_key.strip():
            raise AIProviderError("OPENAI_API_KEY is not configured.")
        self.api_key = api_key.strip()
        self.model = model
        self.timeout_seconds = timeout_seconds
        self._client = client

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        url = "https://api.openai.com/v1/chat/completions"
        payload: dict[str, Any] = {
            "model": self.model,
            "response_format": {"type": "json_object"},
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        try:
            if self._client is not None:
                response = self._client.post(
                    url, json=payload, headers=headers, timeout=self.timeout_seconds
                )
            else:
                with httpx.Client(timeout=self.timeout_seconds) as client:
                    response = client.post(url, json=payload, headers=headers)
        except httpx.TimeoutException as exc:
            raise AIProviderError("OpenAI provider request timed out.") from exc
        except httpx.HTTPError as exc:
            raise AIProviderError("OpenAI provider network error occurred.") from exc

        if response.status_code in (401, 403):
            raise AIProviderError("OpenAI provider authentication failed.")
        if response.status_code >= 400:
            raise AIProviderError(
                f"OpenAI provider returned HTTP {response.status_code}."
            )

        try:
            data = response.json()
            text = data["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise AIProviderError("OpenAI provider returned an unexpected payload.") from exc

        if not isinstance(text, str) or not text.strip():
            raise AIProviderError("OpenAI provider returned an empty response.")
        return text


def get_ai_provider() -> AIProvider:
    """Instantiate the configured AI provider from settings."""
    provider_name = settings.ai_provider.strip().lower()
    if provider_name == "gemini":
        return GeminiProvider(
            api_key=settings.gemini_api_key,
            model=settings.gemini_model,
            timeout_seconds=settings.ai_timeout_seconds,
        )
    if provider_name == "openai":
        return OpenAIProvider(
            api_key=settings.openai_api_key,
            model=settings.openai_model,
            timeout_seconds=settings.ai_timeout_seconds,
        )
    raise AIProviderError(f"Unsupported AI provider: {settings.ai_provider}")

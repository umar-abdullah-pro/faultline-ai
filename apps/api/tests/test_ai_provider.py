import httpx
import pytest

from app.core.config import settings
from app.services.ai_provider import (
    AIProviderError,
    GeminiProvider,
    OpenAIProvider,
    get_ai_provider,
)


def test_gemini_provider_success_and_error_handling() -> None:
    def ok_handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["x-goog-api-key"] == "test-key"
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"text": "thinking...", "thought": True},
                                {"text": '{"findings": []}'},
                            ]
                        }
                    }
                ]
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(ok_handler))
    provider = GeminiProvider(api_key="test-key", client=client)
    assert provider.generate_json("sys", "usr") == '{"findings": []}'

    def auth_fail(_: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "unauthorized"})

    fail_provider = GeminiProvider(
        api_key="bad-key",
        client=httpx.Client(transport=httpx.MockTransport(auth_fail)),
    )
    with pytest.raises(AIProviderError, match="authentication failed"):
        fail_provider.generate_json("sys", "usr")

    def timeout_handler(_: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    timeout_provider = GeminiProvider(
        api_key="key",
        client=httpx.Client(transport=httpx.MockTransport(timeout_handler)),
    )
    with pytest.raises(AIProviderError, match="timed out"):
        timeout_provider.generate_json("sys", "usr")


def test_openai_provider_success_and_errors() -> None:
    def ok_handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == "Bearer sk-test"
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": '{"findings": []}'}}]},
        )

    provider = OpenAIProvider(
        api_key="sk-test",
        client=httpx.Client(transport=httpx.MockTransport(ok_handler)),
    )
    assert provider.generate_json("sys", "usr") == '{"findings": []}'

    def auth_fail(_: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"error": "forbidden"})

    fail_provider = OpenAIProvider(
        api_key="bad",
        client=httpx.Client(transport=httpx.MockTransport(auth_fail)),
    )
    with pytest.raises(AIProviderError, match="authentication failed"):
        fail_provider.generate_json("sys", "usr")


def test_get_ai_provider_selection_and_missing_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "ai_provider", "gemini")
    monkeypatch.setattr(settings, "gemini_api_key", "")
    with pytest.raises(AIProviderError, match="GEMINI_API_KEY"):
        get_ai_provider()

    monkeypatch.setattr(settings, "ai_provider", "openai")
    monkeypatch.setattr(settings, "openai_api_key", "sk-123")
    assert isinstance(get_ai_provider(), OpenAIProvider)

    monkeypatch.setattr(settings, "ai_provider", "unknown")
    with pytest.raises(AIProviderError, match="Unsupported AI provider"):
        get_ai_provider()

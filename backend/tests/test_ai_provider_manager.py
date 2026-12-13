import pytest
import httpx

from app.schemas import LLMVivaQuestionOutput
from app.services.ai_provider_manager import AIProviderManager, OpenAICompatibleProvider
from app.services.gemini_client import GeminiServiceError


class FakeProvider:
    def __init__(self, outcome, is_configured=True):
        self.outcome = outcome
        self.is_configured = is_configured
        self.calls = 0

    def generate_structured(self, **kwargs):
        self.calls += 1
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


def viva_output(target_line=9):
    return LLMVivaQuestionOutput(
        target_line=target_line,
        concept_tag="loop-termination",
        question="Why does this line shrink the search interval?",
        expected_reasoning_points=["The interval must advance."],
        cited_chunk_id=None,
        cited_page_number=None,
        source_quote="",
        covered_in_notes=True,
    )


def manager_for(gemini, groq, openrouter):
    manager = AIProviderManager(gemini_client=gemini)
    manager.groq = groq
    manager.openrouter = openrouter
    return manager


def test_gemini_succeeds_without_fallback():
    gemini = FakeProvider(viva_output())
    groq = FakeProvider(viva_output())
    openrouter = FakeProvider(viva_output())
    manager = manager_for(gemini, groq, openrouter)

    result = manager.generate_structured("sys", "user", LLMVivaQuestionOutput)

    assert result.target_line == 9
    assert gemini.calls == 1
    assert groq.calls == 0
    assert openrouter.calls == 0


def test_gemini_quota_falls_back_to_groq():
    gemini = FakeProvider(GeminiServiceError("quota", status_code=429))
    groq = FakeProvider(viva_output())
    openrouter = FakeProvider(viva_output())
    manager = manager_for(gemini, groq, openrouter)

    result = manager.generate_structured("sys", "user", LLMVivaQuestionOutput)

    assert result.target_line == 9
    assert gemini.calls == 1
    assert groq.calls == 1


def test_gemini_and_groq_unavailable_openrouter_succeeds():
    gemini = FakeProvider(GeminiServiceError("unavailable", status_code=503))
    groq = FakeProvider(GeminiServiceError("unavailable", status_code=503))
    openrouter = FakeProvider(viva_output())
    manager = manager_for(gemini, groq, openrouter)

    result = manager.generate_structured("sys", "user", LLMVivaQuestionOutput)

    assert result.target_line == 9
    assert openrouter.calls == 1


def test_all_providers_unavailable_returns_clear_error():
    gemini = FakeProvider(GeminiServiceError("unavailable", status_code=503))
    groq = FakeProvider(GeminiServiceError("unavailable", status_code=503))
    openrouter = FakeProvider(GeminiServiceError("unavailable", status_code=503))
    manager = manager_for(gemini, groq, openrouter)

    with pytest.raises(GeminiServiceError) as exc:
        manager.generate_structured("sys", "user", LLMVivaQuestionOutput)

    assert exc.value.status_code == 503
    assert "temporarily unavailable" in exc.value.message


def test_all_providers_cooling_down_returns_retry_message():
    gemini = FakeProvider(viva_output())
    groq = FakeProvider(viva_output())
    openrouter = FakeProvider(viva_output())
    manager = manager_for(gemini, groq, openrouter)
    manager.cooldowns = {name: 10_000_000_000.0 for name in manager.provider_order}

    with pytest.raises(GeminiServiceError) as exc:
        manager.generate_structured("sys", "user", LLMVivaQuestionOutput)

    assert exc.value.status_code == 503
    assert "cooling down" in exc.value.message


def test_missing_keys_are_skipped():
    gemini = FakeProvider(viva_output(), is_configured=False)
    groq = FakeProvider(viva_output(), is_configured=False)
    openrouter = FakeProvider(viva_output(), is_configured=False)
    manager = manager_for(gemini, groq, openrouter)

    with pytest.raises(GeminiServiceError) as exc:
        manager.generate_structured("sys", "user", LLMVivaQuestionOutput)

    assert exc.value.status_code == 503
    assert "No AI provider" in exc.value.message


def test_invalid_credentials_fail_over_to_next_provider():
    gemini = FakeProvider(GeminiServiceError("invalid key", status_code=401))
    groq = FakeProvider(viva_output())
    openrouter = FakeProvider(viva_output())
    manager = manager_for(gemini, groq, openrouter)

    result = manager.generate_structured("sys", "user", LLMVivaQuestionOutput)

    assert result.target_line == 9
    assert groq.calls == 1
    assert openrouter.calls == 0
    # Bad credentials are cooled down instead of being retried on every request.
    assert manager._cooldown_active("gemini") is True


def test_provider_specific_bad_request_fails_over():
    gemini = FakeProvider(GeminiServiceError("bad request", status_code=400))
    groq = FakeProvider(viva_output())
    openrouter = FakeProvider(viva_output())
    manager = manager_for(gemini, groq, openrouter)

    result = manager.generate_structured("sys", "user", LLMVivaQuestionOutput)

    assert result.target_line == 9
    assert groq.calls == 1


def test_all_providers_rejecting_returns_clear_error():
    gemini = FakeProvider(GeminiServiceError("invalid key", status_code=401))
    groq = FakeProvider(GeminiServiceError("invalid key", status_code=401))
    openrouter = FakeProvider(GeminiServiceError("invalid key", status_code=401))
    manager = manager_for(gemini, groq, openrouter)

    with pytest.raises(GeminiServiceError) as exc:
        manager.generate_structured("sys", "user", LLMVivaQuestionOutput)

    assert exc.value.status_code == 503
    assert "rejected" in exc.value.message
    assert "gemini: 401" in exc.value.message


def test_malformed_output_try_next_provider():
    gemini = FakeProvider(GeminiServiceError("malformed JSON", status_code=502))
    groq = FakeProvider(viva_output())
    openrouter = FakeProvider(viva_output())
    manager = manager_for(gemini, groq, openrouter)

    result = manager.generate_structured("sys", "user", LLMVivaQuestionOutput)

    assert result.target_line == 9
    assert groq.calls == 1


def test_provider_cooldown_and_recovery(monkeypatch):
    gemini = FakeProvider(GeminiServiceError("quota", status_code=429))
    groq = FakeProvider(viva_output())
    openrouter = FakeProvider(viva_output())
    manager = manager_for(gemini, groq, openrouter)
    manager.cooldown_seconds = 60

    first = manager.generate_structured("sys", "user", LLMVivaQuestionOutput)
    assert first.target_line == 9
    assert gemini.calls == 1

    second = manager.generate_structured("sys", "user", LLMVivaQuestionOutput)
    assert second.target_line == 9
    assert gemini.calls == 1
    assert groq.calls == 2

    manager.cooldowns.clear()
    gemini.outcome = viva_output()
    third = manager.generate_structured("sys", "user", LLMVivaQuestionOutput)
    assert third.target_line == 9
    assert gemini.calls == 2


def test_openai_compatible_provider_parses_structured_json(monkeypatch):
    provider = OpenAICompatibleProvider(
        name="groq",
        base_url="https://example.invalid/v1",
        api_key="test-key",
        model="test-model",
        timeout_seconds=10,
    )

    def fake_post(*args, **kwargs):
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": viva_output().model_dump_json()
                        }
                    }
                ]
            },
            request=httpx.Request("POST", "https://example.invalid/v1/chat/completions"),
        )

    monkeypatch.setattr("app.services.ai_provider_manager.httpx.post", fake_post)
    result = provider.generate_structured("sys", "user", LLMVivaQuestionOutput)
    assert result.target_line == 9


def test_openai_provider_retries_without_response_format(monkeypatch):
    provider = OpenAICompatibleProvider(
        name="groq",
        base_url="https://example.invalid/v1",
        api_key="test-key",
        model="test-model",
        timeout_seconds=10,
    )
    sent: list[dict] = []

    def fake_post(*args, **kwargs):
        sent.append(kwargs["json"])
        request = httpx.Request("POST", "https://example.invalid/v1/chat/completions")
        if len(sent) == 1:
            return httpx.Response(400, json={"error": "response_format unsupported"}, request=request)
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": viva_output().model_dump_json()}}]},
            request=request,
        )

    monkeypatch.setattr("app.services.ai_provider_manager.httpx.post", fake_post)
    result = provider.generate_structured("sys", "user", LLMVivaQuestionOutput)

    assert result.target_line == 9
    assert "response_format" in sent[0]
    assert "response_format" not in sent[1]
    assert "Return ONLY one valid JSON object" in sent[1]["messages"][0]["content"]


def test_openai_compatible_provider_rejects_malformed_json(monkeypatch):
    provider = OpenAICompatibleProvider(
        name="openrouter",
        base_url="https://example.invalid/api/v1",
        api_key="test-key",
        model="test-model",
        timeout_seconds=10,
    )

    def fake_post(*args, **kwargs):
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "{not valid json"}}]},
            request=httpx.Request("POST", "https://example.invalid/api/v1/chat/completions"),
        )

    monkeypatch.setattr("app.services.ai_provider_manager.httpx.post", fake_post)

    with pytest.raises(GeminiServiceError) as exc:
        provider.generate_structured("sys", "user", LLMVivaQuestionOutput)

    assert exc.value.status_code == 502

import time
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.config import get_settings
from app.services.gemini_client import GeminiClient, GeminiServiceError

T = TypeVar("T", bound=BaseModel)

RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
NON_FALLBACK_STATUS_CODES = {400, 401, 403}


class OpenAICompatibleProvider:
    def __init__(
        self,
        name: str,
        base_url: str,
        api_key: str,
        model: str,
        timeout_seconds: int,
    ) -> None:
        self.name = name
        self.base_url = base_url
        self.api_key = api_key.strip()
        self.model = model.strip()
        self.timeout_seconds = timeout_seconds

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self.model)

    def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        response_schema: type[T],
        temperature: float = 0.2,
    ) -> T:
        if not self.is_configured:
            raise GeminiServiceError(
                f"{self.name.upper()} API key is not configured.",
                status_code=503,
            )

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        if self.name == "openrouter":
            headers["X-Title"] = "Noevanta"

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "response_format": {"type": "json_object"},
        }

        def send(body: dict) -> httpx.Response:
            try:
                return httpx.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=body,
                    timeout=self.timeout_seconds,
                )
            except httpx.TimeoutException as exc:
                raise GeminiServiceError(
                    f"{self.name.upper()} request timed out.",
                    status_code=504,
                ) from exc
            except httpx.RequestError as exc:
                raise GeminiServiceError(
                    f"{self.name.upper()} connection failed.",
                    status_code=502,
                ) from exc

        response = send(payload)
        if response.status_code in (400, 422):
            # Some free OpenAI-compatible models reject `response_format`. Retry once
            # with an explicit JSON-only instruction; Pydantic still validates the result.
            retry_payload = {
                **payload,
                "messages": [
                    {
                        "role": "system",
                        "content": system_prompt + "\nReturn ONLY one valid JSON object. No prose, no markdown.",
                    },
                    payload["messages"][1],
                ],
            }
            retry_payload.pop("response_format", None)
            response = send(retry_payload)

        if response.status_code in RETRYABLE_STATUS_CODES:
            raise GeminiServiceError(
                f"{self.name.upper()} is temporarily unavailable.",
                status_code=response.status_code,
            )
        if response.status_code in NON_FALLBACK_STATUS_CODES:
            raise GeminiServiceError(
                f"{self.name.upper()} authentication or request rejected.",
                status_code=response.status_code,
            )
        if response.status_code >= 400:
            raise GeminiServiceError(
                f"{self.name.upper()} request failed.",
                status_code=response.status_code,
            )

        try:
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            if isinstance(content, list):
                content = "".join(
                    part.get("text", "")
                    for part in content
                    if isinstance(part, dict)
                )
            if not isinstance(content, str) or not content.strip():
                raise ValueError("Empty provider response")
            content = content.strip()
            if content.startswith("```"):
                content = content.strip("`")
                if content.lower().startswith("json"):
                    content = content[4:].strip()
            return response_schema.model_validate_json(content)
        except (KeyError, TypeError, IndexError, ValueError, ValidationError) as exc:
            raise GeminiServiceError(
                f"{self.name.upper()} returned malformed JSON.",
                status_code=502,
            ) from exc


class AIProviderManager:
    def __init__(self, gemini_client: GeminiClient | None = None) -> None:
        settings = get_settings()
        self.timeout_seconds = settings.request_timeout_seconds
        self.cooldown_seconds = settings.ai_provider_cooldown_seconds
        self.cooldowns: dict[str, float] = {}

        self.gemini = gemini_client or GeminiClient()
        self.groq = OpenAICompatibleProvider(
            name="groq",
            base_url="https://api.groq.com/openai/v1",
            api_key=settings.groq_api_key,
            model=settings.groq_model,
            timeout_seconds=self.timeout_seconds,
        )
        self.openrouter = OpenAICompatibleProvider(
            name="openrouter",
            base_url="https://openrouter.ai/api/v1",
            api_key=settings.openrouter_api_key,
            model=settings.openrouter_model,
            timeout_seconds=self.timeout_seconds,
        )

        configured_order = [
            name.strip().lower()
            for name in settings.ai_provider_order.split(",")
            if name.strip()
        ]
        allowed = {"gemini", "groq", "openrouter"}
        self.provider_order = [
            name for name in configured_order if name in allowed
        ] or ["gemini", "groq", "openrouter"]
        self.provider_order.extend(
            name for name in ("gemini", "groq", "openrouter")
            if name not in self.provider_order
        )

    def _provider(self, name: str):
        if name == "gemini":
            return self.gemini
        if name == "groq":
            return self.groq
        return self.openrouter

    def _is_configured(self, name: str) -> bool:
        provider = self._provider(name)
        return bool(provider.is_configured)

    def _cooldown_active(self, name: str) -> bool:
        until = self.cooldowns.get(name, 0.0)
        if until <= time.monotonic():
            self.cooldowns.pop(name, None)
            return False
        return True

    def _set_cooldown(self, name: str, status_code: int) -> None:
        if status_code == 429:
            duration = self.cooldown_seconds
        elif status_code in (500, 502, 503, 504):
            duration = min(60, self.cooldown_seconds)
        else:
            duration = 0
        if duration:
            self.cooldowns[name] = time.monotonic() + duration

    def get_status(self) -> dict[str, bool]:
        return {
            name: self._is_configured(name) and not self._cooldown_active(name)
            for name in self.provider_order
        }

    def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        response_schema: type[T],
        temperature: float = 0.2,
    ) -> T:
        last_error: GeminiServiceError | None = None
        provider_errors: dict[str, int] = {}
        attempted = 0

        for name in self.provider_order:
            if attempted >= 3:
                break
            if not self._is_configured(name):
                continue
            if self._cooldown_active(name):
                continue

            attempted += 1
            provider = self._provider(name)
            try:
                return provider.generate_structured(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    response_schema=response_schema,
                    temperature=temperature,
                )
            except GeminiServiceError as exc:
                last_error = exc
                status_code = exc.status_code
                provider_errors[name] = status_code

                if status_code in NON_FALLBACK_STATUS_CODES:
                    # One provider rejecting its key/model must not take the app down:
                    # try the next configured provider, but cool down bad credentials.
                    if status_code in (401, 403):
                        self.cooldowns[name] = time.monotonic() + self.cooldown_seconds
                    continue

                if status_code in RETRYABLE_STATUS_CODES:
                    self._set_cooldown(name, status_code)
                    continue

                if status_code == 502:
                    continue

                raise

        if last_error:
            detail = ", ".join(f"{name}: {status}" for name, status in provider_errors.items())
            if any(status in NON_FALLBACK_STATUS_CODES for status in provider_errors.values()):
                raise GeminiServiceError(
                    f"All configured AI providers rejected the request ({detail}). Check the provider API keys and model names.",
                    status_code=503,
                )
            raise GeminiServiceError(
                f"All configured AI providers are temporarily unavailable ({detail}). Please retry shortly.",
                status_code=503,
            )
        if any(self._is_configured(name) for name in self.provider_order):
            raise GeminiServiceError(
                "All configured AI providers are temporarily cooling down after recent failures. Please retry shortly.",
                status_code=503,
            )
        raise GeminiServiceError(
            "No AI provider is configured.",
            status_code=503,
        )

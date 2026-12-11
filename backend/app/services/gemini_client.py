import time
from typing import TypeVar

from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from pydantic import BaseModel, ValidationError

from app.config import get_settings

T = TypeVar("T", bound=BaseModel)


class GeminiServiceError(Exception):
    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class GeminiClient:
    def __init__(self, api_key: str | None = None, model: str | None = None, embedding_model: str | None = None) -> None:
        settings = get_settings()
        self.api_key = (api_key if api_key is not None else settings.gemini_api_key).strip()
        self.model = model or settings.gemini_model
        self.embedding_model = embedding_model or settings.gemini_embedding_model
        self.timeout_seconds = settings.request_timeout_seconds
        self._client = genai.Client(api_key=self.api_key) if self.api_key else None

    @property
    def is_configured(self) -> bool:
        return bool(self._client)

    def embed_texts(self, texts: list[str], task_type: str = "RETRIEVAL_DOCUMENT") -> list[list[float]] | None:
        if not self._client or not texts:
            return None
        try:
            vectors: list[list[float]] = []
            batch_size = 32
            for start in range(0, len(texts), batch_size):
                batch = texts[start : start + batch_size]
                response = self._client.models.embed_content(
                    model=self.embedding_model,
                    contents=batch,
                    config=types.EmbedContentConfig(
                        task_type=task_type,
                        http_options=types.HttpOptions(timeout=self.timeout_seconds * 1000),
                    ),
                )
                if not response.embeddings:
                    return None
                for emb in response.embeddings:
                    vectors.append(list(emb.values))
            return vectors
        except Exception:  # noqa: BLE001 - embedding fallback is intentional
            # Allow RAG service to degrade gracefully to local deterministic vector embeddings
            return None

    def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        response_schema: type[T],
        temperature: float = 0.2,
    ) -> T:
        if not self._client:
            raise GeminiServiceError(
                "GEMINI_API_KEY is not configured. Set it in your backend .env file to use AI generation.",
                status_code=503,
            )
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                response = self._client.models.generate_content(
                    model=self.model,
                    contents=user_prompt,
                    config=types.GenerateContentConfig(
                        http_options=types.HttpOptions(timeout=self.timeout_seconds * 1000),
                        system_instruction=system_prompt,
                        response_mime_type="application/json",
                        response_schema=response_schema,
                        temperature=temperature,
                    ),
                )
                break
            except genai_errors.APIError as exc:
                code = getattr(exc, "code", None)
                last_error = exc
                if code in (408, 429, 503, 504) and attempt < 2:
                    time.sleep(0.25 * (2 ** attempt))
                    continue
                if code == 429:
                    raise GeminiServiceError("Gemini API rate limit reached. Please retry shortly.", status_code=429) from exc
                if code in (408, 504):
                    raise GeminiServiceError("Gemini API timed out. Please retry.", status_code=504) from exc
                if code == 503:
                    raise GeminiServiceError("Gemini API is temporarily unavailable.", status_code=503) from exc
                raise GeminiServiceError(f"Gemini API error: {exc}", status_code=502) from exc
            except TimeoutError as exc:
                last_error = exc
                if attempt < 2:
                    time.sleep(0.25 * (2 ** attempt))
                    continue
                raise GeminiServiceError("Gemini request timed out.", status_code=504) from exc
            except Exception as exc:
                raise GeminiServiceError(f"Unexpected AI service error: {exc}", status_code=502) from exc
        else:
            raise GeminiServiceError(f"Gemini request failed after retries: {last_error}", status_code=502)

        parsed = getattr(response, "parsed", None)
        if isinstance(parsed, response_schema):
            return parsed
        if parsed is not None:
            try:
                return response_schema.model_validate(parsed)
            except ValidationError as exc:
                raise GeminiServiceError(f"AI response failed schema validation: {exc}", status_code=502) from exc

        raw_text = getattr(response, "text", None)
        if not raw_text:
            raise GeminiServiceError("AI returned an empty response.", status_code=502)
        try:
            return response_schema.model_validate_json(raw_text)
        except ValidationError as exc:
            raise GeminiServiceError(f"AI JSON failed schema validation: {exc}", status_code=502) from exc

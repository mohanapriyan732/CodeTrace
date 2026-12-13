from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "CodeTrace API"
    app_version: str = "0.1.0"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_embedding_model: str = "text-embedding-004"
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-20b"
    openrouter_api_key: str = ""
    openrouter_model: str = "openrouter/free"
    ai_provider_cooldown_seconds: int = 300
    ai_provider_order: str = "gemini,groq,openrouter"

    database_path: str = "./data/codetrace.db"
    upload_dir: str = "./data/uploads"
    max_upload_mb: int = 10

    allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    rate_limit_per_minute: int = 30
    request_timeout_seconds: int = 30
    environment: str = "development"
    enable_review_demo_tools: bool = False

    @property
    def origins_list(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    def ensure_dirs(self) -> None:
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        Path(self.upload_dir).mkdir(parents=True, exist_ok=True)

    def validate_security(self) -> None:
        if not self.allowed_origins.strip():
            raise RuntimeError("ALLOWED_ORIGINS must contain at least one explicit frontend origin.")
        origins = self.origins_list
        if any(origin == "*" for origin in origins):
            raise RuntimeError("Wildcard CORS origins are not allowed.")
        if self.environment.lower() == "production" and not any(
                key.strip()
                for key in (
                    self.gemini_api_key,
                    self.groq_api_key,
                    self.openrouter_api_key,
                )
        ):
            raise RuntimeError(
                "Configure at least one AI provider key: GEMINI_API_KEY, GROQ_API_KEY, or OPENROUTER_API_KEY."
            )


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_dirs()
    return settings

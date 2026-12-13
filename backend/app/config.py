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
    database_url: str = ""
    database_pool_size: int = 5
    database_timeout_seconds: int = 10
    upload_dir: str = "./data/uploads"
    max_upload_mb: int = 10
    supabase_url: str = ""
    supabase_service_role_key: str = ""
    supabase_storage_bucket: str = "noevanta-materials"
    supabase_timeout_seconds: int = 20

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

    @property
    def supabase_storage_configured(self) -> bool:
        return bool(self.supabase_url.strip() and self.supabase_service_role_key.strip())

    @property
    def storage_backend(self) -> str:
        return "supabase" if self.supabase_storage_configured else "local"

    def ensure_dirs(self) -> None:
        if not self.database_url.strip():
            Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        if not self.supabase_storage_configured:
            Path(self.upload_dir).mkdir(parents=True, exist_ok=True)

    def validate_security(self) -> None:
        if self.database_url.strip() and not self.database_url.lower().startswith(
            ("postgres://", "postgresql://")
        ):
            raise RuntimeError("DATABASE_URL must be a PostgreSQL connection string.")
        if (self.supabase_url.strip() or self.supabase_service_role_key.strip()) and not self.supabase_storage_configured:
            raise RuntimeError(
                "Supabase Storage requires both SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY."
            )
        if self.supabase_url.strip() and not self.supabase_url.startswith("https://"):
            raise RuntimeError("SUPABASE_URL must use HTTPS.")
        if self.environment.lower() == "production":
            if not self.database_url.strip():
                raise RuntimeError(
                    "DATABASE_URL is required in production so Render's ephemeral filesystem is not used for learning data."
                )
            if not self.supabase_storage_configured:
                raise RuntimeError(
                    "SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required in production for durable material storage."
                )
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

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


REPO_ROOT = Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "Faultline AI"
    api_v1_prefix: str = "/api/v1"
    database_url: str = (
        "postgresql+psycopg://faultline:local_dev_password@localhost:5432/faultline_db"
    )
    ai_provider: str = "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    ai_timeout_seconds: float = 45.0
    project_storage_dir: str = "./storage/projects"
    max_upload_size_mb: int = 50
    max_extracted_size_mb: int = 100
    max_archive_entries: int = 5000
    cors_origins: str = "http://localhost:5173"

    model_config = SettingsConfigDict(
        env_file=str(REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        """Return parsed list of allowed CORS origins."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def resolved_storage_dir(self) -> Path:
        """Resolve project storage directory anchored to repo root when relative."""
        storage_path = Path(self.project_storage_dir)
        if not storage_path.is_absolute():
            return (REPO_ROOT / storage_path).resolve()
        return storage_path.resolve()


settings = Settings()

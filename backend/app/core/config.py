"""Application settings, read from environment variables and `.env` files.

Values are looked up in the process environment first, then in `backend/.env`,
then in the repository-root `.env`. Never commit a `.env` file.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # Later files win, so backend/.env overrides the repo-root .env.
        env_file=(REPO_DIR / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database: a local SQLite file (backend/gapfix.db by default).
    # Relative paths in DATABASE_URL, e.g. "sqlite:///./gapfix.db", are resolved from backend/.
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'gapfix.db').as_posix()}"

    # Gemini (used only to phrase explanations; never for answers, scores or citations)
    gemini_api_key: str | None = None
    gemini_model: str | None = None
    gemini_timeout_s: float = 20.0

    # Embeddings / retrieval
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    chroma_path: Path = BACKEND_DIR / "vector_store"
    retrieval_top_k: int = 5
    # Minimum cosine similarity for a passage to count as evidence. Tune on the benchmark.
    # With bge-small, unrelated text scored ~0.38-0.55 and on-concept passages ~0.84-0.95.
    similarity_min: float = 0.6
    # Minimum combined score for tagging a chunk with a concept. Tune on the benchmark.
    tag_min: float = 0.5

    # Files
    upload_dir: Path = BACKEND_DIR / "uploads"
    cache_dir: Path = BACKEND_DIR / "cache"
    max_upload_mb: int = 25
    max_pdf_pages: int = 1500

    # Web
    app_secret: str = "dev-insecure-change-me"
    cors_origins: list[str] = ["http://localhost:3000"]

    @field_validator("database_url")
    @classmethod
    def _resolve_sqlite_path(cls, value: str) -> str:
        prefix = "sqlite:///"
        if not value.startswith(prefix):
            return value
        path = value[len(prefix):]
        if not path or path == ":memory:" or Path(path).is_absolute():
            return value
        return prefix + (BACKEND_DIR / path).resolve().as_posix()

    @field_validator("chroma_path", "upload_dir", "cache_dir")
    @classmethod
    def _resolve_relative_to_backend(cls, value: Path) -> Path:
        return value if value.is_absolute() else (BACKEND_DIR / value).resolve()

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()

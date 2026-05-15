"""
TailorTalk AI – Centralized configuration using pydantic-settings.
Loads .env from the project root (two levels up from this file).
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve the project root (.env lives alongside docker-compose.yml)
_THIS_FILE = Path(__file__).resolve()
# backend/utils/config.py → go up 3 levels to project root
_PROJECT_ROOT = _THIS_FILE.parent.parent.parent
_ENV_FILE = _PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── LLM ────────────────────────────────────────────────────
    llm_provider: Literal["gemini", "groq", "openai"] = "gemini"
    llm_model: str = "gemini-1.5-flash"
    gemini_api_key: str = ""
    groq_api_key: str = ""
    openai_api_key: str = ""

    # ── Google Drive ────────────────────────────────────────────
    google_service_account_file: str = "credentials/service_account.json"
    google_drive_folder_id: str = "1qkx58doSeYrcLjHPDysJyVJ36PsSqqlt"

    # ── Backend ─────────────────────────────────────────────────
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    backend_reload: bool = True
    secret_key: str = "tailortalk-dev-secret"

    # ── Frontend ────────────────────────────────────────────────
    backend_url: str = "http://localhost:8000"

    # ── App ─────────────────────────────────────────────────────
    max_results: int = 20
    rate_limit_per_minute: int = 30
    log_level: str = "INFO"

    @field_validator("gemini_api_key", "groq_api_key", "openai_api_key", mode="before")
    @classmethod
    def strip_whitespace(cls, v: str) -> str:
        return v.strip() if v else ""

    @property
    def active_api_key(self) -> str:
        """Return the API key for the configured provider."""
        mapping = {
            "gemini": self.gemini_api_key,
            "groq": self.groq_api_key,
            "openai": self.openai_api_key,
        }
        return mapping.get(self.llm_provider, "")

    @property
    def service_account_path(self) -> Path:
        """Resolve service account path relative to project root."""
        p = Path(self.google_service_account_file)
        if p.is_absolute():
            return p
        return _PROJECT_ROOT / p


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached singleton settings object."""
    return Settings()

"""Centralized configuration for models, token budgets, and observability."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_primary_model: str = Field(default="gpt-4o-mini", alias="OPENAI_PRIMARY_MODEL")
    openai_fallback_model: str = Field(default="gpt-4o-mini", alias="OPENAI_FALLBACK_MODEL")

    tavily_api_key: str = Field(default="", alias="TAVILY_API_KEY")

    langfuse_public_key: str = Field(default="", alias="LANGFUSE_PUBLIC_KEY")
    langfuse_secret_key: str = Field(default="", alias="LANGFUSE_SECRET_KEY")
    langfuse_host: str = Field(default="http://localhost:3000", alias="LANGFUSE_HOST")

    database_url: str = Field(
        default="sqlite:///agent_checkpoints.db",
        alias="DATABASE_URL",
    )

    agent_token_budget: int = Field(default=2000, alias="AGENT_TOKEN_BUDGET")
    agent_max_iterations: int = Field(default=3, alias="AGENT_MAX_ITERATIONS")
    agent_use_mock_llm: bool = Field(default=False, alias="AGENT_USE_MOCK_LLM")

    @property
    def has_openai_key(self) -> bool:
        return bool(self.openai_api_key and not self.openai_api_key.startswith("sk-your-"))

    @property
    def has_langfuse_keys(self) -> bool:
        return bool(
            self.langfuse_public_key
            and self.langfuse_secret_key
            and not self.langfuse_public_key.startswith("pk-lf-local")
        ) or bool(os.getenv("LANGFUSE_PUBLIC_KEY") and os.getenv("LANGFUSE_SECRET_KEY"))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()

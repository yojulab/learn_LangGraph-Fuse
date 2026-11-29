"""LangFuse client and CallbackHandler factory with safe offline fallback."""

from __future__ import annotations

from typing import Any

from agent_core.config import get_settings


def get_langfuse_client() -> Any | None:
    """Return a configured Langfuse client, or None if credentials are absent."""
    settings = get_settings()
    if not settings.has_langfuse_keys:
        return None
    try:
        from langfuse import Langfuse

        return Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            host=settings.langfuse_host,
        )
    except Exception:
        return None


def build_langfuse_callbacks(
    session_id: str | None = None,
    user_id: str | None = None,
    tags: list[str] | None = None,
) -> list[Any]:
    """Return LangChain CallbackHandler list when LangFuse is configured; else empty list."""
    settings = get_settings()
    if not settings.has_langfuse_keys:
        return []
    try:
        from langfuse.callback import CallbackHandler

        handler = CallbackHandler(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            host=settings.langfuse_host,
            session_id=session_id,
            user_id=user_id,
            tags=tags or ["agent-engineering"],
        )
        return [handler]
    except Exception:
        return []

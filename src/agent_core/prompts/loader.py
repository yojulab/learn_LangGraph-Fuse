"""Prompt template loader with LangFuse remote fetch and local YAML fallback."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

TEMPLATES_DIR = Path(__file__).resolve().parent / "templates"


class PromptSpec(BaseModel):
    """Structured prompt specification loaded from YAML or remote store."""

    name: str
    version: str = "1.0.0"
    description: str = ""
    system: str
    human: str = "{input}"
    variables: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    def to_chat_prompt(self) -> ChatPromptTemplate:
        """Compile spec into a LangChain ChatPromptTemplate."""
        return ChatPromptTemplate.from_messages(
            [
                ("system", self.system.strip()),
                ("human", self.human.strip()),
            ]
        )


class PromptLoader:
    """Load prompts from LangFuse (if enabled) with automatic local YAML fallback."""

    def __init__(
        self,
        templates_dir: Path | None = None,
        langfuse_client: Any | None = None,
    ) -> None:
        self.templates_dir = templates_dir or TEMPLATES_DIR
        self.langfuse_client = langfuse_client

    def load_local(self, name: str) -> PromptSpec:
        """Load a prompt specification from local YAML templates."""
        path = self.templates_dir / f"{name}.yaml"
        if not path.exists():
            raise FileNotFoundError(f"Local prompt template not found: {path}")
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        return PromptSpec(**raw)

    def load(
        self,
        name: str,
        label: str = "production",
        prefer_remote: bool = True,
    ) -> tuple[PromptSpec, str]:
        """Load prompt from LangFuse remote first; fall back to local YAML on failure.

        Returns:
            Tuple of (PromptSpec, source) where source is 'langfuse' or 'local_fallback'.
        """
        if prefer_remote and self.langfuse_client is not None:
            try:
                remote = self.langfuse_client.get_prompt(name, label=label)
                prompt_text = getattr(remote, "prompt", None)
                if isinstance(prompt_text, list):
                    system_msg = next(
                        (m["content"] for m in prompt_text if m.get("role") == "system"),
                        "",
                    )
                    human_msg = next(
                        (m["content"] for m in prompt_text if m.get("role") == "user"),
                        "{input}",
                    )
                else:
                    system_msg = str(prompt_text or "")
                    human_msg = "{input}"

                spec = PromptSpec(
                    name=name,
                    version=str(getattr(remote, "version", "remote")),
                    system=system_msg,
                    human=human_msg,
                    metadata={"label": label, "remote": True},
                )
                return spec, "langfuse"
            except Exception:
                pass

        return self.load_local(name), "local_fallback"

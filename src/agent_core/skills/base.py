"""Pydantic-backed BaseSkill abstraction compatible with LangChain tools."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field


class SkillResult(BaseModel):
    """Standardized output envelope returned by all domain skills."""

    skill_name: str
    success: bool = True
    data: Any = None
    source: str = "primary"
    error: str | None = None


class BaseSkill(ABC):
    """Abstract base class for type-safe, intent-bindable agent skills."""

    name: str
    description: str
    intents: list[str]
    args_schema: type[BaseModel]

    @abstractmethod
    def run(self, **kwargs: Any) -> SkillResult:
        """Execute skill logic with validated keyword arguments."""

    def to_langchain_tool(self) -> StructuredTool:
        """Convert this skill into a LangChain StructuredTool."""

        def _invoke(**kwargs: Any) -> str:
            result = self.run(**kwargs)
            return result.model_dump_json(ensure_ascii=False)

        return StructuredTool.from_function(
            func=_invoke,
            name=self.name,
            description=self.description,
            args_schema=self.args_schema,
        )


class EmptySkillInput(BaseModel):
    """Default empty schema for parameterless skills."""

    query: str = Field(default="", description="Optional query string")

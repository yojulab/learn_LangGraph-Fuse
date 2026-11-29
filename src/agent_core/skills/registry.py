"""Intent-based dynamic skill registry."""

from __future__ import annotations

from langchain_core.tools import StructuredTool

from agent_core.skills.base import BaseSkill
from agent_core.skills.sommelier_lookup import SommelierLookupSkill
from agent_core.skills.web_search import WebSearchSkill


class SkillRegistry:
    """Central registry for registering and binding skills by intent."""

    def __init__(self) -> None:
        self._skills: dict[str, BaseSkill] = {}

    def register(self, skill: BaseSkill) -> None:
        """Register a skill instance by its unique name."""
        self._skills[skill.name] = skill

    def get(self, name: str) -> BaseSkill:
        """Retrieve a registered skill by name."""
        if name not in self._skills:
            raise KeyError(f"Skill '{name}' is not registered.")
        return self._skills[name]

    def list_names(self) -> list[str]:
        """Return all registered skill names."""
        return sorted(self._skills.keys())

    def for_intent(self, intent: str) -> list[BaseSkill]:
        """Return skills matching the given intent (or wildcard '*')."""
        return [
            skill
            for skill in self._skills.values()
            if intent in skill.intents or "*" in skill.intents
        ]

    def tools_for_intent(self, intent: str) -> list[StructuredTool]:
        """Return LangChain StructuredTools bound to the specified intent."""
        return [skill.to_langchain_tool() for skill in self.for_intent(intent)]


def build_default_registry() -> SkillRegistry:
    """Create a SkillRegistry populated with core course skills."""
    registry = SkillRegistry()
    registry.register(WebSearchSkill())
    registry.register(SommelierLookupSkill())
    return registry

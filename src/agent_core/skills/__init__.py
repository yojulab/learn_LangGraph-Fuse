"""Typed skill registry and domain skills."""

from agent_core.skills.base import BaseSkill, SkillResult
from agent_core.skills.fallback_rules import deterministic_fallback_skill, intent_unsupported_response
from agent_core.skills.registry import SkillRegistry, build_default_registry
from agent_core.skills.sommelier_lookup import SommelierLookupSkill
from agent_core.skills.web_search import WebSearchSkill

__all__ = [
    "BaseSkill",
    "SkillResult",
    "SkillRegistry",
    "build_default_registry",
    "SommelierLookupSkill",
    "WebSearchSkill",
    "deterministic_fallback_skill",
    "intent_unsupported_response",
]

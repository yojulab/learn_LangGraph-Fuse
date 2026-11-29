"""Unit tests for Pydantic skill schemas and SkillRegistry."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from agent_core.skills.registry import build_default_registry
from agent_core.skills.sommelier_lookup import SommelierLookupInput


def test_skill_registry_intent_binding() -> None:
    registry = build_default_registry()
    food_skills = [s.name for s in registry.for_intent("food")]
    assert "sommelier_lookup" in food_skills
    assert "web_search" in food_skills


def test_sommelier_lookup_executes_against_sample_csv() -> None:
    registry = build_default_registry()
    sommelier = registry.get("sommelier_lookup")
    res = sommelier.run(dish_flavor="citrus apple crisp", top_k=2)
    assert res.success is True
    assert len(res.data["matches"]) == 2


def test_sommelier_input_validation_rejects_empty_query() -> None:
    with pytest.raises(ValidationError):
        SommelierLookupInput(dish_flavor="", top_k=2)

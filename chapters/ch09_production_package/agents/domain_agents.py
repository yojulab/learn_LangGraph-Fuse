"""Domain specialist nodes (weather, food/wine, place, activity, unsupported)."""

from __future__ import annotations

from typing import Any

from agent_core.fallback.node_guard import node_guard
from agent_core.skills.fallback_rules import intent_unsupported_response
from agent_core.skills.registry import build_default_registry


def _run_skill_safely(intent: str, query: str) -> dict[str, Any]:
    registry = build_default_registry()
    outputs: list[str] = []

    if intent in ("food", "travel_multi"):
        sommelier = registry.get("sommelier_lookup")
        wine_res = sommelier.run(dish_flavor=query, top_k=2)
        if wine_res.success and wine_res.data.get("matches"):
            titles = ", ".join(m["title"] for m in wine_res.data["matches"])
            outputs.append(f"[소믈리에 추천 와인] {titles}")

    web_skill = registry.get("web_search")
    search_res = web_skill.run(query=f"[{intent}] {query}", max_results=2)
    if search_res.success:
        items = search_res.data.get("results", [])
        summary = "; ".join(item.get("title", "") for item in items)
        outputs.append(f"[{intent} 검색 결과({search_res.source})] {summary}")

    return {"agent_outputs": outputs}


@node_guard(max_retries=1)
def weather_node(state: dict[str, Any]) -> dict[str, Any]:
    return _run_skill_safely("weather", state["query"])


@node_guard(max_retries=1)
def food_node(state: dict[str, Any]) -> dict[str, Any]:
    return _run_skill_safely("food", state["query"])


@node_guard(max_retries=1)
def place_node(state: dict[str, Any]) -> dict[str, Any]:
    return _run_skill_safely("place", state["query"])


@node_guard(max_retries=1)
def activity_node(state: dict[str, Any]) -> dict[str, Any]:
    return _run_skill_safely("activity", state["query"])


def unsupported_node(state: dict[str, Any]) -> dict[str, Any]:
    res = intent_unsupported_response(state.get("query", ""))
    return {
        "agent_outputs": [res.data["message"]],
        "fallback_mode": "level_3_unsupported",
    }

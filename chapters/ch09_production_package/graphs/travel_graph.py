"""Production multi-agent Travel & Sommelier StateGraph."""

from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph

from chapters.ch09_production_package.agents.domain_agents import (
    activity_node,
    food_node,
    place_node,
    unsupported_node,
    weather_node,
)
from chapters.ch09_production_package.agents.intent import intent_node
from chapters.ch09_production_package.agents.summary import summary_node


class TravelGraphState(TypedDict):
    """Shared state passed across multi-agent travel workflow."""

    query: str
    intent: str
    agent_outputs: Annotated[list[str], operator.add]
    final_answer: str
    fallback_mode: str


def route_by_intent(state: TravelGraphState) -> list[str]:
    """Route to one or multiple domain specialists based on classified intent."""
    intent = state.get("intent", "place")
    if intent == "intent_unsupported":
        return ["unsupported"]
    if intent == "travel_multi":
        return ["weather", "food", "place"]
    if intent in ("weather", "food", "place", "activity"):
        return [intent]
    return ["place"]


def build_travel_graph(checkpointer: Any | None = None):
    """Build and compile the multi-agent travel StateGraph."""
    builder = StateGraph(TravelGraphState)
    builder.add_node("intent", intent_node)
    builder.add_node("weather", weather_node)
    builder.add_node("food", food_node)
    builder.add_node("place", place_node)
    builder.add_node("activity", activity_node)
    builder.add_node("unsupported", unsupported_node)
    builder.add_node("summary", summary_node)

    builder.add_edge(START, "intent")
    builder.add_conditional_edges(
        "intent",
        route_by_intent,
        ["weather", "food", "place", "activity", "unsupported"],
    )
    for node_name in ("weather", "food", "place", "activity", "unsupported"):
        builder.add_edge(node_name, "summary")
    builder.add_edge("summary", END)

    return builder.compile(checkpointer=checkpointer)


def run_travel_query(
    query: str,
    callbacks: list[Any] | None = None,
    thread_id: str | None = None,
) -> TravelGraphState:
    """Convenience runner for CLI, API, and evaluation pipelines."""
    graph = build_travel_graph()
    config: dict[str, Any] = {}
    if callbacks:
        config["callbacks"] = callbacks
    if thread_id:
        config["configurable"] = {"thread_id": thread_id}

    initial_state: TravelGraphState = {
        "query": query,
        "intent": "",
        "agent_outputs": [],
        "final_answer": "",
        "fallback_mode": "none",
    }
    return graph.invoke(initial_state, config=config)

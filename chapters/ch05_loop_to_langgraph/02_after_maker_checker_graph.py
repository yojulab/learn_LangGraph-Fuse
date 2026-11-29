"""Ch 05-2 [After]: LangGraph StateGraph 기반 Maker-Checker 루프 및 폴백 탈출 그래프."""

from __future__ import annotations

from typing import Annotated, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages


class LoopState(TypedDict):
    """Explicit state schema replacing ad-hoc while loop variables."""

    task: str
    messages: Annotated[list, add_messages]
    draft: str
    critique: str
    status: str  # PASS | REVISE | FALLBACK
    iteration_count: int
    max_iterations: int
    fallback_mode: str


def generator_node(state: LoopState) -> dict:
    """Maker node: produce or refine draft using previous critique."""
    next_iter = state.get("iteration_count", 0) + 1
    critique = state.get("critique", "")
    if critique:
        draft = f"[v{next_iter}] '{state['task']}' 개선안 (반영: {critique})"
    else:
        draft = f"[v{next_iter}] '{state['task']}' 초기 초안"
    return {"draft": draft, "iteration_count": next_iter}


def evaluator_node(state: LoopState) -> dict:
    """Checker node: inspect draft quality independently."""
    draft = state.get("draft", "")
    if "개선안" in draft or state.get("iteration_count", 0) >= 2:
        return {"status": "PASS", "critique": "품질 기준 충족"}
    return {"status": "REVISE", "critique": "구체적 근거 및 실행 단계 보완 필요"}


def fallback_node(state: LoopState) -> dict:
    """Escape node triggered when max_iterations is exceeded."""
    return {
        "status": "FALLBACK",
        "fallback_mode": "max_iterations_exceeded",
        "draft": f"[안전 폴백] 최대 반복({state['max_iterations']}) 초과로 현재 초안을 안전 반환합니다: {state['draft']}",
    }


def route_after_eval(state: LoopState) -> Literal["end", "retry", "fallback"]:
    """Conditional edge routing after evaluator."""
    if state.get("status") == "PASS":
        return "end"
    if state.get("iteration_count", 0) >= state.get("max_iterations", 3):
        return "fallback"
    return "retry"


def build_maker_checker_graph():
    """Compile the Maker-Checker StateGraph."""
    builder = StateGraph(LoopState)
    builder.add_node("generator", generator_node)
    builder.add_node("evaluator", evaluator_node)
    builder.add_node("fallback", fallback_node)

    builder.add_edge(START, "generator")
    builder.add_edge("generator", "evaluator")
    builder.add_conditional_edges(
        "evaluator",
        route_after_eval,
        {
            "end": END,
            "retry": "generator",
            "fallback": "fallback",
        },
    )
    builder.add_edge("fallback", END)
    return builder.compile()


if __name__ == "__main__":
    graph = build_maker_checker_graph()
    result = graph.invoke(
        {
            "task": "제주도 1박 2일 일정 요약",
            "messages": [],
            "draft": "",
            "critique": "",
            "status": "",
            "iteration_count": 0,
            "max_iterations": 3,
            "fallback_mode": "none",
        }
    )
    print(f"Final status={result['status']}, iterations={result['iteration_count']}")
    print("Draft:", result["draft"])

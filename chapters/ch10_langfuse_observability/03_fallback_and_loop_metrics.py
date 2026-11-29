"""Ch 10-3: 루프 반복 횟수 및 폴백 발동률을 커스텀 Score로 계산/기록하는 예제."""

from __future__ import annotations

import importlib

from agent_core.observability.langfuse_client import get_langfuse_client

_ch05_mod = importlib.import_module("chapters.ch05_loop_to_langgraph.02_after_maker_checker_graph")
build_maker_checker_graph = _ch05_mod.build_maker_checker_graph


def compute_loop_metrics(iterations: int, fallback_mode: str) -> dict[str, float]:
    """Compute operational metrics for LangFuse custom scoring."""
    return {
        "loop_iterations": float(iterations),
        "fallback_triggered": 0.0 if fallback_mode in ("none", "level_1_primary") else 1.0,
    }


def main() -> None:
    graph = build_maker_checker_graph()
    res = graph.invoke(
        {
            "task": "LangFuse 운영 지표 설계",
            "messages": [],
            "draft": "",
            "critique": "",
            "status": "",
            "iteration_count": 0,
            "max_iterations": 3,
            "fallback_mode": "none",
        }
    )
    metrics = compute_loop_metrics(res["iteration_count"], res["fallback_mode"])
    print("Computed operational metrics:", metrics)

    client = get_langfuse_client()
    if client is not None:
        print("LangFuse client available -> ready to call client.score(...)")
    else:
        print("LangFuse offline -> metrics logged locally only.")


if __name__ == "__main__":
    main()

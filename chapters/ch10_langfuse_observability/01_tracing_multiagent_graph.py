"""Ch 10-1: Ch09 Travel Graph에 LangFuse CallbackHandler를 연동해 Trace 트리를 수집하는 예제."""

from __future__ import annotations

from agent_core.observability.langfuse_client import build_langfuse_callbacks
from chapters.ch09_production_package.graphs.travel_graph import run_travel_query


def main() -> None:
    callbacks = build_langfuse_callbacks(
        session_id="ch10-trace-demo",
        user_id="student-01",
        tags=["ch10", "multiagent", "trace"],
    )
    print(f"LangFuse callbacks active: {bool(callbacks)}")
    result = run_travel_query(
        "부산 해운대 맛집과 어울리는 화이트 와인 추천",
        callbacks=callbacks,
        thread_id="ch10-trace-demo",
    )
    print("Intent:", result["intent"])
    print("Fallback Tier:", result["fallback_mode"])
    print("Answer:", result["final_answer"])


if __name__ == "__main__":
    main()

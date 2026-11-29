"""Ch 03-1: Primary -> Degraded AI -> Deterministic Rule 3단계 AI 폴백 실습."""

from __future__ import annotations

from langchain_core.runnables import RunnableLambda

from agent_core.fallback.chain_fallback import ThreeTierFallbackRunner


def main() -> None:
    failing_primary = RunnableLambda(lambda _: (_ for _ in ()).throw(RuntimeError("Primary API 503")))
    working_degraded = RunnableLambda(lambda _: "[Degraded AI] 간략 응답: 제주도는 해산물과 화이트 와인 페어링을 추천합니다.")

    runner = ThreeTierFallbackRunner(primary_llm=failing_primary, degraded_llm=working_degraded)
    outcome_l2 = runner.invoke("제주도 해산물 와인 추천", intent="food")
    print("Scenario 1 (Primary Fail -> L2):", outcome_l2.model_dump())

    failing_degraded = RunnableLambda(lambda _: (_ for _ in ()).throw(TimeoutError("Degraded Timeout")))
    runner_l3 = ThreeTierFallbackRunner(primary_llm=failing_primary, degraded_llm=failing_degraded)
    outcome_l3 = runner_l3.invoke("내일 제주도 날씨", intent="weather")
    print("Scenario 2 (All AI Fail -> L3):", outcome_l3.model_dump())


if __name__ == "__main__":
    main()

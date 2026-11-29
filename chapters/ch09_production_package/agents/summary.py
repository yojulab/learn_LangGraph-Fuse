"""Summary synthesizer node with 3-tier fallback support."""

from __future__ import annotations

from typing import Any

from langchain_core.runnables import RunnableLambda

from agent_core.config import get_settings
from agent_core.fallback.chain_fallback import ThreeTierFallbackRunner


def summary_node(state: dict[str, Any]) -> dict[str, Any]:
    """Aggregate agent outputs into final user-facing answer."""
    query = state.get("query", "")
    intent = state.get("intent", "general")
    outputs = state.get("agent_outputs", [])
    joined = "\n".join(f"- {item}" for item in outputs) if outputs else "수집된 정보 없음"

    if intent == "intent_unsupported":
        return {
            "final_answer": outputs[0] if outputs else "지원하지 않는 요청입니다.",
            "fallback_mode": state.get("fallback_mode", "level_3_unsupported"),
        }

    settings = get_settings()
    if settings.has_openai_key and not settings.agent_use_mock_llm:
        from langchain_openai import ChatOpenAI

        primary_llm = ChatOpenAI(model=settings.openai_primary_model, temperature=0.2)
        degraded_llm = ChatOpenAI(model=settings.openai_fallback_model, temperature=0.0, max_tokens=256)
    else:
        primary_llm = RunnableLambda(
            lambda prompt_val: f"[종합 안내 - {intent}]\n질문: {query}\n수집 결과:\n{joined}"
        )
        degraded_llm = RunnableLambda(lambda _: f"[경량 안내] {joined}")

    runner = ThreeTierFallbackRunner(primary_llm=primary_llm, degraded_llm=degraded_llm)
    outcome = runner.invoke(
        user_input=query,
        intent=intent,
        context={"query": query, "agent_outputs": joined},
    )
    return {
        "final_answer": outcome.answer,
        "fallback_mode": outcome.tier,
    }

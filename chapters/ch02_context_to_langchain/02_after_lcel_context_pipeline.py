"""Ch 02-2 [After]: Select + Compress + Structure(CoT) LCEL 컨텍스트 파이프라인."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, trim_messages
from langchain_core.runnables import RunnableLambda, RunnableParallel
from pydantic import BaseModel, Field

from agent_core.config import PROJECT_ROOT


class StructuredCoTResponse(BaseModel):
    """Structured output separating reasoning from final user-facing answer."""

    reasoning: str = Field(..., description="단계별 추론 근거")
    answer: str = Field(..., description="사용자에게 전달할 최종 답변")
    selected_examples_count: int = Field(default=0)


def select_relevant_examples(query: str, category: str | None = None, k: int = 2) -> list[dict[str, str]]:
    """Select only relevant few-shot examples instead of dumping all examples."""
    examples_path = PROJECT_ROOT / "datas" / "few_shot_examples.json"
    examples: list[dict[str, str]] = json.loads(examples_path.read_text(encoding="utf-8"))
    if category:
        filtered = [ex for ex in examples if ex.get("category") == category]
        if filtered:
            return filtered[:k]
    keywords = set(query.lower().split())
    scored = sorted(
        examples,
        key=lambda ex: sum(1 for kw in keywords if kw in ex["input"].lower()),
        reverse=True,
    )
    return scored[:k]


def compress_history(messages: list[BaseMessage], max_tokens: int = 300) -> list[BaseMessage]:
    """Compress message history within token budget using LangChain trim_messages."""
    return trim_messages(
        messages,
        max_tokens=max_tokens,
        strategy="last",
        token_counter=lambda msgs: sum(len(str(m.content)) // 2 + 4 for m in msgs),
        allow_partial=False,
    )


def build_context_pipeline() -> RunnableParallel[Any]:
    """Construct Select + Compress LCEL preparation pipeline."""
    return RunnableParallel(
        query=RunnableLambda(lambda x: x["query"]),
        selected_examples=RunnableLambda(
            lambda x: select_relevant_examples(x["query"], category=x.get("category"), k=2)
        ),
        compressed_history=RunnableLambda(
            lambda x: compress_history(x.get("history", []), max_tokens=x.get("max_tokens", 300))
        ),
    )


if __name__ == "__main__":
    sample_history: list[BaseMessage] = [
        HumanMessage(content=f"이전 질문 {i}") if i % 2 == 0 else AIMessage(content=f"이전 답변 {i}")
        for i in range(20)
    ]
    pipeline = build_context_pipeline()
    prepared = pipeline.invoke(
        {"query": "버터 갈릭 쉬림프 와인 추천", "category": "food_wine", "history": sample_history}
    )
    print("[After] Selected examples:", len(prepared["selected_examples"]))
    print("[After] Compressed history count:", len(prepared["compressed_history"]))

"""Rule-based and LLM-as-a-Judge evaluators for LangFuse experiments."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class EvalResult(BaseModel):
    """Structured evaluation score for a single agent response."""

    score: float = Field(..., ge=0.0, le=1.0)
    passed: bool
    reason: str
    evaluator_name: str = "rule_based"


def evaluate_response_rules(
    query: str,
    response: str,
    expected_keywords: list[str] | None = None,
    min_length: int = 10,
) -> EvalResult:
    """Deterministic rule-based evaluator checking non-emptiness and keyword coverage."""
    text = (response or "").strip()
    if len(text) < min_length:
        return EvalResult(
            score=0.0,
            passed=False,
            reason=f"Response too short ({len(text)} < {min_length})",
        )

    if expected_keywords:
        hits = [kw for kw in expected_keywords if kw.lower() in text.lower()]
        ratio = len(hits) / len(expected_keywords)
        return EvalResult(
            score=round(ratio, 3),
            passed=ratio >= 0.5,
            reason=f"Matched {len(hits)}/{len(expected_keywords)} keywords: {hits}",
        )

    return EvalResult(
        score=1.0,
        passed=True,
        reason=f"Non-empty response for query '{query[:40]}'",
    )


def evaluate_with_llm_judge(
    llm: Any,
    query: str,
    response: str,
    criteria: str = "정확성, 유용성, 안전성",
) -> EvalResult:
    """Score response using an LLM-as-a-Judge structured output call."""
    prompt = (
        f"평가 기준: {criteria}\n"
        f"질문: {query}\n"
        f"응답: {response}\n\n"
        "0.0~1.0 점수와 한 줄 사유를 'SCORE: <숫자> | REASON: <사유>' 형식으로 답하세요."
    )
    raw = str(llm.invoke(prompt).content if hasattr(llm.invoke(prompt), "content") else llm.invoke(prompt))
    score = 0.8
    if "SCORE:" in raw:
        try:
            part = raw.split("SCORE:", 1)[1].split("|", 1)[0].strip()
            score = max(0.0, min(1.0, float(part)))
        except ValueError:
            score = 0.5
    return EvalResult(
        score=score,
        passed=score >= 0.7,
        reason=raw.strip(),
        evaluator_name="llm_as_a_judge",
    )

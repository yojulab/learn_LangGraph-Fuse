"""Ch.11 질의 복잡도 기반 Reasoning Effort 라우팅 & 불확실 시 상향 재시도 Cascading (`effort_router.py`)."""

from __future__ import annotations

import re
from typing import Any, Literal

from shared.llm_factory import create_chat_model

HIGH_COMPLEXITY_KEYWORDS = (
    "충돌",
    "취업규칙 제14조",
    "취업규칙 제19조",
    "취업규칙 제24조",
    "취업규칙 제27조",
    "무효",
    "포괄임금",
    "퇴직금",
    "소급",
    "100만",
    "최저임금 미달",
    "1.2배",
    "120%",
)

ARTICLE_CITATION_RE = re.compile(r"제\s*\d+\s*조")


def classify_query_effort(question: str) -> Literal["low", "high"]:
    """단순 복지·일반 수당 FAQ는 `low` effort(경량 모델), 규범 충돌·퇴직금·소급 정산은 `high` effort로 분류한다."""
    if any(kw in question for kw in HIGH_COMPLEXITY_KEYWORDS):
        return "high"
    return "low"


def is_low_effort_sufficient(response_text: str) -> bool:
    """Cascading 품질 게이트: 불확실 표현이 없고 필수 법령/규칙 조문(`제N조`)이 인용되었는지 확인한다."""
    if not response_text or len(response_text.strip()) < 20:
        return False
    uncertain_markers = ("모르겠", "확인이 어렵", "판단할 수 없", "[LOW_CONFIDENCE]")
    if any(m in response_text for m in uncertain_markers):
        return False
    return bool(ARTICLE_CITATION_RE.search(response_text))


def invoke_with_effort_cascading(
    question: str,
    *,
    prompt_text: str | None = None,
    simulated_low_draft: str | None = None,
) -> dict[str, Any]:
    """1차 복잡도 라우팅 후, `low` 응답이 품질 기준 미달이면 `high` effort 모델로 자동 상향 재시도(Cascading)한다."""
    initial_effort = classify_query_effort(question)
    effective_prompt = prompt_text or question

    # 모델 단가 가중치 (1K 토큰당 상대 비용: low=1.0x 경량 모델, high=3.2x 고추론 모델)
    if initial_effort == "high":
        high_llm = create_chat_model(reasoning_effort="high")
        msg = high_llm.invoke(effective_prompt)
        usage = getattr(msg, "usage_metadata", None) or {"total_tokens": 120}
        return {
            "initial_effort": "high",
            "final_effort": "high",
            "cascaded": False,
            "answer": str(msg.content),
            "tokens_used": int(usage["total_tokens"]),
            "relative_cost_units": round(int(usage["total_tokens"]) * 3.2, 2),
        }

    # Low effort 경량 모델 1차 호출
    low_llm = create_chat_model(reasoning_effort="low")
    low_msg = low_llm.invoke(effective_prompt)
    low_text = simulated_low_draft if simulated_low_draft is not None else str(low_msg.content)
    low_usage = getattr(low_msg, "usage_metadata", None) or {"total_tokens": 60}
    low_tokens = int(low_usage["total_tokens"])

    if is_low_effort_sufficient(low_text):
        return {
            "initial_effort": "low",
            "final_effort": "low",
            "cascaded": False,
            "answer": low_text,
            "tokens_used": low_tokens,
            "relative_cost_units": round(low_tokens * 1.0, 2),
        }

    # 품질 미달 감지 -> High effort 상향 재시도 (Cascading)
    high_llm = create_chat_model(reasoning_effort="high")
    high_msg = high_llm.invoke(effective_prompt)
    high_usage = getattr(high_msg, "usage_metadata", None) or {"total_tokens": 130}
    high_tokens = int(high_usage["total_tokens"])
    return {
        "initial_effort": "low",
        "final_effort": "high",
        "cascaded": True,
        "answer": str(high_msg.content),
        "tokens_used": low_tokens + high_tokens,
        "relative_cost_units": round(low_tokens * 1.0 + high_tokens * 3.2, 2),
    }

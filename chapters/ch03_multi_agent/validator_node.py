"""Ch.03 `PolicyValidator` 노드: 유리조건 우선 원칙 및 PII 마스킹 검증 + `retry_count < 2` 루프 분기."""

from __future__ import annotations

from typing import Literal

from langgraph.types import Command

from shared.pii_masker import contains_unmasked_pii
from shared.schemas import HRState

MAX_VALIDATOR_RETRIES = 2


def policy_validator_node(
    state: HRState,
) -> Command[Literal["policy_subgraph", "payroll_subgraph", "labor_law_subgraph", "composer_node"]]:
    """전문가 서브그래프 초안을 검증하여 재생성 루프(`retry_count < 2`) 또는 HR 에스컬레이션으로 분기한다."""
    domain_res = dict(state.get("domain_result") or {})
    retry_count = int(state.get("retry_count", 0))

    draft_amount = int(domain_res.get("draft_amount", 0))
    statutory_floor = int(domain_res.get("statutory_floor", 0))
    favorable_target = int(domain_res.get("favorable_target", statutory_floor))
    draft_explanation = str(domain_res.get("draft_explanation", ""))

    violations: list[str] = []
    if draft_amount < statutory_floor:
        violations.append(
            f"강행법규 위반(유리조건 우선 원칙 위배): 사내 규정 초안({draft_amount:,}원)이 "
            f"근로기준법 최저 기준({statutory_floor:,}원)에 미달합니다."
        )
    elif draft_amount < favorable_target:
        violations.append(
            f"유리조건 누락: 사내 유리 기준({favorable_target:,}원) 대신 낮은 금액({draft_amount:,}원)이 산정되었습니다."
        )

    if contains_unmasked_pii(draft_explanation):
        violations.append("PII 마스킹 위반: 초안 설명에 마스킹되지 않은 개인식별정보가 포함되어 있습니다.")

    if not violations:
        return Command(
            update={
                "validation_passed": True,
                "validation_feedback": None,
                "escalated_to_hr": False,
            },
            goto="composer_node",
        )

    feedback_msg = " / ".join(violations)
    if retry_count < MAX_VALIDATOR_RETRIES:
        target_specialist = str(domain_res.get("specialist", "policy_subgraph"))
        if target_specialist not in {"policy_subgraph", "payroll_subgraph", "labor_law_subgraph"}:
            target_specialist = "policy_subgraph"
        return Command(
            update={
                "validation_passed": False,
                "validation_feedback": feedback_msg,
                "retry_count": retry_count + 1,
            },
            goto=target_specialist,  # type: ignore[arg-type]
        )

    # retry_count >= 2 초과 시 무한 루프를 차단하고 HR 담당자 에스컬레이션으로 전환
    return Command(
        update={
            "validation_passed": False,
            "validation_feedback": feedback_msg,
            "escalated_to_hr": True,
        },
        goto="composer_node",
    )

"""PayLaw-Guard 핵심 데이터 계약 (Pydantic v2 Models & TypedDict States)."""

from __future__ import annotations

from typing import Any, List, Literal, Optional, TypedDict

from langchain_core.messages import BaseMessage
from pydantic import BaseModel, Field

STANDARD_DISCLAIMER = (
    "본 리포트는 근로기준법 및 사내 취업규칙에 기반한 자동 산정 참고 자료이며, "
    "법적 효력을 갖는 유권해석이 아닙니다. 최종 정산 및 법률 판단은 HR 부서 또는 공인노무사와 확인하시기 바랍니다."
)


class LawReference(BaseModel):
    source: Literal["근로기준법", "사내취업규칙"]
    article: str = Field(description="조항 번호 (예: 제56조, 취업규칙 제14조)")
    summary: str = Field(description="해당 조항의 핵심 요약")


class PayrollAuditReport(BaseModel):
    query_type: Literal["급여수당", "연차휴가", "퇴직금", "취업규칙", "기타"]
    base_hourly_wage: int = Field(ge=0, description="통상시급(원)")
    calculated_amount: int = Field(ge=0, description="산식 엔진이 계산한 최종 금액(원)")
    applied_rule: Literal["근로기준법", "사내취업규칙", "동일"]
    references: List[LawReference] = Field(min_length=1)
    explanation: str = Field(description="직원에게 전달할 자연어 해설")
    requires_hr_approval: bool = Field(default=False, description="고위험/정정 건 HITL 필요 여부")
    disclaimer: str = Field(description="법적 효력 면책 문구 포함 필수")


class LaborJudgeVerdict(BaseModel):
    """Ch.09 LLM-as-a-Judge 구조화 채점 스키마."""

    favorable_priority_compliance: Literal[0, 1] = Field(
        description="유리조건 우선 원칙 준수 여부 (1=준수, 0=위반)"
    )
    citation_accuracy: int = Field(
        ge=1, le=5, description="법령·취업규칙 조문 인용 정확성 (1~5점)"
    )
    temporal_validity: Literal[0, 1] = Field(
        description="개정 시점(적용 연도 최저임금/법령) 유효성 (1=유효, 0=구법 오적용)"
    )
    rationale: str = Field(description="채점 근거 요약")


class HRState(TypedDict, total=False):
    """멀티 에이전트 및 상태 그래프 공통 상태 스키마."""

    messages: List[BaseMessage]
    employee_id: Optional[str]
    intent: Optional[str]
    params: dict[str, Any]
    domain_result: dict[str, Any]
    validation_passed: bool
    validation_feedback: Optional[str]
    retry_count: int
    escalated_to_hr: bool
    audit_report: Optional[dict[str, Any]]
    final_answer: Optional[str]

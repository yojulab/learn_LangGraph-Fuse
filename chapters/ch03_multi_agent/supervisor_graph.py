"""Ch.03 Router-Specialist + PolicyValidator + Subgraph 멀티 에이전트 상위 그래프 (`supervisor_graph.py`)."""

from __future__ import annotations

from typing import Any, Literal

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

import visualizer
from chapters.ch03_multi_agent.subgraphs import (
    labor_law_subgraph,
    payroll_subgraph,
    policy_subgraph,
)
from chapters.ch03_multi_agent.validator_node import policy_validator_node
from shared.payroll_engine import HITL_APPROVAL_THRESHOLD_KRW
from shared.pii_masker import mask_pii
from shared.schemas import STANDARD_DISCLAIMER, HRState, LawReference, PayrollAuditReport


def router_node(
    state: HRState,
) -> Command[Literal["labor_law_subgraph", "policy_subgraph", "payroll_subgraph"]]:
    """사용자 질의와 파라미터를 분석해 도메인 전문가 서브그래프로 `Command` 라우팅한다."""
    last_msg = str(state["messages"][-1].content) if state.get("messages") else ""
    params = dict(state.get("params") or {})

    if any(kw in last_msg for kw in ("취업규칙", "사내 규정", "회사 규정", "120%", "1.2배", "제14조", "제15조", "제19조", "제20조", "제24조")):
        intent = "policy"
        goto_target: Literal["labor_law_subgraph", "policy_subgraph", "payroll_subgraph"] = "policy_subgraph"
    elif any(kw in last_msg for kw in ("근로기준법 조문", "법적 기준만", "법령 원문")) and not params.get("hourly_wage"):
        intent = "labor_law"
        goto_target = "labor_law_subgraph"
    else:
        intent = "payroll"
        goto_target = "payroll_subgraph"

    return Command(
        update={
            "intent": intent,
            "retry_count": int(state.get("retry_count", 0)),
            "validation_passed": False,
            "escalated_to_hr": False,
        },
        goto=goto_target,
    )


def composer_node(state: HRState) -> dict[str, Any]:
    """검증 통과 결과(또는 재시도 초과 시 HR 에스컬레이션)를 최종 `PayrollAuditReport`로 통합한다."""
    domain_res = dict(state.get("domain_result") or {})
    escalated = bool(state.get("escalated_to_hr", False))
    feedback = state.get("validation_feedback")

    raw_refs = domain_res.get("references") or [
        LawReference(source="근로기준법", article="제56조", summary="연장·야간·휴일 가산수당 기준").model_dump()
    ]
    refs = [LawReference.model_validate(r) for r in raw_refs]
    amount = int(domain_res.get("draft_amount", 0))
    hourly_wage = int(domain_res.get("base_hourly_wage", 20000))

    if escalated:
        explanation = mask_pii(
            f"[HR 담당자 에스컬레이션] 규정 검증 재시도 한도(2회) 초과로 자동 응답을 보류하고 "
            f"노무·HR 담당자에게 이관합니다. 사유: {feedback}"
        )
        requires_hr = True
    else:
        explanation = mask_pii(str(domain_res.get("draft_explanation", "")))
        requires_hr = amount >= HITL_APPROVAL_THRESHOLD_KRW

    report = PayrollAuditReport(
        query_type=domain_res.get("query_type", "급여수당"),
        base_hourly_wage=hourly_wage,
        calculated_amount=amount,
        applied_rule=domain_res.get("applied_rule", "근로기준법"),
        references=refs,
        explanation=explanation,
        requires_hr_approval=requires_hr,
        disclaimer=STANDARD_DISCLAIMER,
    )
    return {
        "audit_report": report.model_dump(),
        "final_answer": report.explanation,
        "messages": [AIMessage(content=report.explanation)],
    }


def build_supervisor_graph():
    builder = StateGraph(HRState)
    builder.add_node("router_node", router_node)
    builder.add_node("labor_law_subgraph", labor_law_subgraph)
    builder.add_node("policy_subgraph", policy_subgraph)
    builder.add_node("payroll_subgraph", payroll_subgraph)
    builder.add_node("policy_validator_node", policy_validator_node)
    builder.add_node("composer_node", composer_node)

    builder.add_edge(START, "router_node")
    builder.add_edge("labor_law_subgraph", "policy_validator_node")
    builder.add_edge("policy_subgraph", "policy_validator_node")
    builder.add_edge("payroll_subgraph", "policy_validator_node")
    builder.add_edge("composer_node", END)
    return builder.compile()


def main() -> None:
    graph = build_supervisor_graph()
    scenarios = [
        (
            "취업규칙 제14조(연장 1.2배 불리 충돌)",
            "취업규칙 제14조에 연장수당이 1.2배인데 시급 20,000원 연장 10시간 수당은?",
            {"case_type": "overtime", "hourly_wage": 20000, "overtime_hours": 10.0, "policy_claims_120_overtime": True},
        ),
        (
            "취업규칙 제15조(야간 0.6배 유리 우선)",
            "취업규칙 제15조 야간근로 60% 가산 기준 시급 20,000원 야간 5시간 수당은?",
            {"case_type": "overtime", "hourly_wage": 20000, "night_hours": 5.0},
        ),
        (
            "취업규칙 제19조(11개월차 연차 5일 제한 무효)",
            "취업규칙 제19조상 1년 미만 연차 최대 5일이라는데 11개월 개근(시급 15,000원) 수당은?",
            {"case_type": "annual_leave", "hourly_wage": 15000, "months_worked": 11, "attendance_rate": 1.0},
        ),
    ]
    rows = []
    for title, q, params in scenarios:
        out = graph.invoke({"messages": [HumanMessage(content=q)], "params": params})
        rep = out["audit_report"]
        rows.append(
            [
                title,
                out["intent"],
                str(out.get("retry_count", 0)),
                rep["applied_rule"],
                f"{rep['calculated_amount']:,}원",
            ]
        )

    visualizer.render_cli_table(
        "Ch.03 Router-Specialist + PolicyValidator 유리조건 우선 검증 결과",
        ["충돌 시나리오", "라우팅", "교정 재시도", "최종 적용 규범", "확정 금액"],
        rows,
    )
    visualizer.save_mermaid_html(
        "ch03_multi_agent.html",
        "Ch.03 멀티 에이전트: Router-Specialist Subgraphs + PolicyValidator",
        'flowchart LR\n'
        '  U["직원 질의"] --> R["router_node\\n(Command)"]\n'
        '  R --> L["labor_law_subgraph"]\n'
        '  R --> P["policy_subgraph"]\n'
        '  R --> C["payroll_subgraph"]\n'
        '  L --> V["policy_validator_node\\n(유리조건 우선 · PII 검증)"]\n'
        '  P --> V\n'
        '  C --> V\n'
        '  V -- "위반 & retry < 2" --> P\n'
        '  V -- "통과 / HR 이관" --> M["composer_node"]',
        note="사내 취업규칙이 근로기준법에 미달하면 PolicyValidator가 즉시 감지해 법정 기준으로 재생성하거나 HR 담당자에게 에스컬레이션합니다.",
    )


if __name__ == "__main__":
    main()

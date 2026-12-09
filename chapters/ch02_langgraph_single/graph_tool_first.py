"""Ch.02 LangGraph Single Agent: StateGraph, Tool-First, PostgresSaver(InMemory 폴백), HITL interrupt."""

from __future__ import annotations

import json
import os
import re
from typing import Any, Optional

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.types import Command, interrupt

import visualizer
from shared.llm_factory import create_chat_model
from shared.payroll_engine import (
    HITL_APPROVAL_THRESHOLD_KRW,
    calc_overtime_pay,
    check_minimum_wage,
)
from shared.pii_masker import mask_pii
from shared.schemas import STANDARD_DISCLAIMER, LawReference, PayrollAuditReport


class SingleAgentState(MessagesState):
    """`MessagesState`를 확장한 단일 급여·노무 에이전트 상태."""

    intent: str
    params: dict[str, Any]
    calc_result: dict[str, Any]
    is_high_risk: bool
    hr_approval: Optional[dict[str, Any]]
    audit_report: Optional[dict[str, Any]]


def create_checkpointer(conn_string: str | None = None) -> tuple[BaseCheckpointSaver, str]:
    """`PostgresSaver` 연결을 시도하고 미설치·미기동 환경에서는 `InMemorySaver`로 안전 폴백한다."""
    dsn = conn_string or (
        os.getenv("HR_DATABASE_URL") if os.getenv("PAYLAW_USE_POSTGRES_SAVER") == "1" else None
    )
    if dsn:
        try:
            import psycopg
            from langgraph.checkpoint.postgres import PostgresSaver  # type: ignore[import-not-found]

            conn = psycopg.connect(dsn, autocommit=True)
            saver = PostgresSaver(conn)
            saver.setup()
            return saver, "PostgresSaver"
        except Exception:
            pass
    return InMemorySaver(), "InMemorySaver"


def _extract_optional_number(pattern: str, text: str) -> float | None:
    m = re.search(pattern, text)
    if not m:
        return None
    return float(m.group(1).replace(",", ""))


def parse_input(state: SingleAgentState) -> dict[str, Any]:
    """1단계(Tool-First): 현재 턴 메시지를 최우선 파싱하고 생략된 필드는 이전 멀티턴 상태에서 계승한다."""
    existing_params = dict(state.get("params") or {})
    last_msg = str(state["messages"][-1].content) if state.get("messages") else ""

    if "최저임금" in last_msg or (not last_msg and existing_params.get("mode") == "minimum_wage"):
        intent = "minimum_wage"
        msg_salary = _extract_optional_number(r"월급\s*([\d,]+)\s*원?", last_msg)
        msg_weekly = _extract_optional_number(r"주\s*([\d.]+)\s*시간", last_msg)
        msg_year = _extract_optional_number(r"(202[5-9])년", last_msg)

        monthly_salary = int(msg_salary if msg_salary is not None else existing_params.get("monthly_salary", 2_100_000))
        weekly_hours = float(msg_weekly if msg_weekly is not None else existing_params.get("weekly_hours", 40.0))
        year = int(msg_year if msg_year is not None else existing_params.get("year", 2026))
        params = {"mode": "minimum_wage", "monthly_salary": monthly_salary, "weekly_hours": weekly_hours, "year": year}
    else:
        intent = "overtime_allowance"
        prev_calc = state.get("calc_result") or {}
        msg_wage = _extract_optional_number(r"시급\s*([\d,]+)\s*원?", last_msg)
        msg_ot = _extract_optional_number(r"연장(?:근로)?\s*([\d.]+)\s*시간", last_msg)
        msg_nt = _extract_optional_number(r"야간(?:근로)?\s*([\d.]+)\s*시간", last_msg)
        msg_hd = _extract_optional_number(r"휴일(?:근로)?\s*([\d.]+)\s*시간", last_msg)

        has_new_hours_in_msg = any(v is not None for v in (msg_ot, msg_nt, msg_hd))
        hourly_wage = int(
            msg_wage
            if msg_wage is not None
            else existing_params.get("hourly_wage", prev_calc.get("hourly_wage", 20000))
        )
        overtime_hours = float(
            msg_ot
            if msg_ot is not None
            else (0.0 if has_new_hours_in_msg else existing_params.get("overtime_hours", 0.0))
        )
        night_hours = float(
            msg_nt
            if msg_nt is not None
            else (0.0 if has_new_hours_in_msg else existing_params.get("night_hours", 0.0))
        )
        holiday_hours = float(
            msg_hd
            if msg_hd is not None
            else (0.0 if has_new_hours_in_msg else existing_params.get("holiday_hours", 0.0))
        )
        params = {
            "mode": "overtime",
            "hourly_wage": hourly_wage,
            "overtime_hours": overtime_hours,
            "night_hours": night_hours,
            "holiday_hours": holiday_hours,
        }

    return {"intent": intent, "params": params, "hr_approval": None}


def run_payroll_tool(state: SingleAgentState) -> dict[str, Any]:
    """2단계(Tool-First): LLM 호출 전 결정론적 산식 엔진으로 수당/최저임금을 계산하고 고액 위험 여부를 판정한다."""
    params = state["params"]
    if state["intent"] == "minimum_wage":
        res = check_minimum_wage(
            monthly_salary=int(params["monthly_salary"]),
            weekly_hours=float(params["weekly_hours"]),
            year=int(params.get("year", 2026)),
        )
        amount = int(res["shortfall"])
        calc_result = {
            **res,
            "hourly_wage": res["effective_hourly_wage"],
            "calculated_amount": amount,
            "article": "제6조",
            "summary": f"{res['year']}년 법정 최저임금(월 {res['monthly_paid_hours']}시간 기준 {res['legal_min_monthly_salary']:,}원) 대비 판정",
        }
    else:
        res = calc_overtime_pay(
            hourly_wage=int(params["hourly_wage"]),
            overtime_hours=float(params["overtime_hours"]),
            night_hours=float(params["night_hours"]),
            holiday_hours=float(params["holiday_hours"]),
        )
        amount = int(res["total_allowance"])
        calc_result = {
            **res,
            "calculated_amount": amount,
            "article": "제56조",
            "summary": "연장 1.5배, 야간 0.5배 가산, 휴일 8시간 이내 1.5배·초과 2.0배 산정",
        }

    is_high_risk = amount >= HITL_APPROVAL_THRESHOLD_KRW
    return {"calc_result": calc_result, "is_high_risk": is_high_risk}


def hitl_approval_gate(state: SingleAgentState) -> dict[str, Any]:
    """2.5단계(HITL): 정정·산정 금액이 100만 원 이상인 고위험 건은 `interrupt()`로 정지해 HR 승인을 대기한다."""
    if not state.get("is_high_risk"):
        return {"hr_approval": {"approved": True, "reviewer": "AUTO_BELOW_1M"}}

    amount = int(state["calc_result"]["calculated_amount"])
    decision = interrupt(
        {
            "event": "HIGH_VALUE_PAYROLL_ADJUSTMENT",
            "threshold_krw": HITL_APPROVAL_THRESHOLD_KRW,
            "calculated_amount": amount,
            "message": f"산정 금액({amount:,}원)이 100만 원 이상이므로 HR 담당자 승인이 필요합니다.",
        }
    )
    if isinstance(decision, dict):
        approval = decision
    else:
        approval = {"approved": bool(decision), "reviewer": "HR_MANAGER"}
    return {"hr_approval": approval}


def generate_explanation(state: SingleAgentState) -> dict[str, Any]:
    """3단계: 결정론적 계산 결과 JSON과 HR 승인 상태를 LLM에 전달하여 자연어 해설만 생성한다."""
    calc = state["calc_result"]
    approval = state.get("hr_approval") or {"approved": True}
    approved = bool(approval.get("approved", True))
    reviewer = str(approval.get("reviewer", "HR_MANAGER"))

    base_wage = int(calc["hourly_wage"])
    final_amount = int(calc["calculated_amount"]) if approved else 0
    status_prefix = (
        f"[HR 승인 완료: {reviewer}] "
        if state.get("is_high_risk") and approved
        else (f"[HR 반려: {approval.get('note', '재검토 필요')}] " if not approved else "")
    )

    draft_payload = {
        "query_type": "급여수당",
        "base_hourly_wage": base_wage,
        "calculated_amount": final_amount,
        "applied_rule": "근로기준법",
        "references": [
            LawReference(
                source="근로기준법",
                article=str(calc["article"]),
                summary=str(calc["summary"]),
            ).model_dump()
        ],
        "explanation": (
            f"{status_prefix}통상시급 {base_wage:,}원 기준 산정 금액은 {final_amount:,}원입니다. "
            f"({calc['summary']})"
        ),
        "requires_hr_approval": bool(state.get("is_high_risk", False)),
        "disclaimer": STANDARD_DISCLAIMER,
    }

    llm = create_chat_model().with_structured_output(PayrollAuditReport, method="json_schema")
    report: PayrollAuditReport = llm.invoke(
        [
            SystemMessage(content="산식 엔진 JSON을 그대로 유지하여 PayrollAuditReport로 해설하세요."),
            HumanMessage(content=json.dumps(draft_payload, ensure_ascii=False)),
        ]
    )
    return {"audit_report": report.model_dump()}


def postprocess_mask(state: SingleAgentState) -> dict[str, Any]:
    """4단계: 최종 응답 및 리포트 내 PII(주민번호·전화번호·계좌·이메일)를 재마스킹하여 반환한다."""
    raw_report = dict(state["audit_report"] or {})
    user_context = str(state["messages"][-1].content) if state.get("messages") else ""
    masked_context = mask_pii(user_context)
    clean_explanation = mask_pii(f"{raw_report.get('explanation', '')} | 요청 요약: {masked_context}")
    raw_report["explanation"] = clean_explanation
    validated = PayrollAuditReport.model_validate(raw_report)
    return {
        "audit_report": validated.model_dump(),
        "messages": [AIMessage(content=validated.explanation)],
    }


def build_single_agent_graph(checkpointer: BaseCheckpointSaver | None = None):
    saver = checkpointer if checkpointer is not None else create_checkpointer()[0]
    builder = StateGraph(SingleAgentState)
    builder.add_node("parse_input", parse_input)
    builder.add_node("run_payroll_tool", run_payroll_tool)
    builder.add_node("hitl_approval_gate", hitl_approval_gate)
    builder.add_node("generate_explanation", generate_explanation)
    builder.add_node("postprocess_mask", postprocess_mask)

    builder.add_edge(START, "parse_input")
    builder.add_edge("parse_input", "run_payroll_tool")
    builder.add_edge("run_payroll_tool", "hitl_approval_gate")
    builder.add_edge("hitl_approval_gate", "generate_explanation")
    builder.add_edge("generate_explanation", "postprocess_mask")
    builder.add_edge("postprocess_mask", END)
    return builder.compile(checkpointer=saver)


def main() -> None:
    saver, saver_name = create_checkpointer()
    graph = build_single_agent_graph(saver)

    low_cfg = {"configurable": {"thread_id": "demo-low-risk"}}
    low_out = graph.invoke(
        {"messages": [HumanMessage(content="시급 20,000원 연장 10시간 야간 2시간 수당 계산해줘 (010-2222-3333)")]},
        config=low_cfg,
    )

    high_cfg = {"configurable": {"thread_id": "demo-high-risk"}}
    paused = graph.invoke(
        {"messages": [HumanMessage(content="시급 30,000원 누락 연장 25시간 소급 정산 요청합니다.")]},
        config=high_cfg,
    )
    resumed = graph.invoke(
        Command(resume={"approved": True, "reviewer": "HR팀장(박지민)", "note": "출퇴근 태그 대조 완료"}),
        config=high_cfg,
    )

    visualizer.render_cli_table(
        f"Ch.02 Tool-First 단일 에이전트 & HITL 실행 결과 (Checkpointer={saver_name})",
        ["시나리오", "산정 금액", "고위험(>=100만원)", "중단 여부", "최종 처리"],
        [
            [
                "일반 수당 조회",
                f"{low_out['audit_report']['calculated_amount']:,}원",
                str(low_out["is_high_risk"]),
                "중단 없음",
                low_out["audit_report"]["explanation"][:62] + "...",
            ],
            [
                "고액 소급 정산(HITL)",
                f"{resumed['audit_report']['calculated_amount']:,}원",
                str(resumed["is_high_risk"]),
                "interrupt() 발동" if "__interrupt__" in paused else "대기",
                resumed["audit_report"]["explanation"][:62] + "...",
            ],
        ],
    )
    visualizer.save_mermaid_html(
        "ch02_langgraph_single.html",
        "Ch.02 LangGraph 단일 에이전트: Tool-First & 100만 원 HITL interrupt()",
        'flowchart LR\n'
        '  A["parse_input"] --> B["run_payroll_tool"]\n'
        '  B --> C{"is_high_risk\\n>= 1,000,000원?"}\n'
        '  C -- "No" --> D["generate_explanation"]\n'
        '  C -- "Yes" --> H["interrupt()\\nHR 승인 대기"]\n'
        '  H -- "Command(resume=...)" --> D\n'
        '  D --> E["postprocess_mask"] --> F(["PayrollAuditReport"])',
        note="산식 도구가 먼저 금액과 위험도를 확정하고, 100만 원 이상 정정 건은 체크포인터에 상태를 보존한 채 사람 승인을 기다립니다.",
    )


if __name__ == "__main__":
    main()

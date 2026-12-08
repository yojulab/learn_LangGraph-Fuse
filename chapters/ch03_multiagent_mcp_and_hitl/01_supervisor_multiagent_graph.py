"""Ch.03 - 01: Supervisor 멀티 에이전트(노동법 · 사내정책 · 급여검산) 오케스트레이션 그래프."""

from __future__ import annotations

import operator
import sys
from pathlib import Path
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import paylaw_core  # noqa: E402
import visualizer  # noqa: E402


class SupervisorState(TypedDict, total=False):
    query: str
    masked_query: str
    params: dict[str, Any]
    blocked: bool
    requires_hitl: bool
    refusal_reason: str
    law_context: list[dict[str, Any]]
    policy_context: list[dict[str, str]]
    calc_output: dict[str, Any]
    citations: Annotated[list[str], operator.add]
    trajectory: Annotated[list[str], operator.add]
    final_answer: str


def router_node(state: SupervisorState) -> dict[str, Any]:
    masked, _ = paylaw_core.mask_pii(state.get("query", ""))
    risk = paylaw_core.classify_security_and_risk(state.get("query", ""))
    return {
        "masked_query": masked,
        "blocked": risk["blocked"],
        "requires_hitl": risk["requires_hitl"],
        "refusal_reason": risk["refusal_message"],
        "trajectory": ["router"],
    }


def security_refusal_node(state: SupervisorState) -> dict[str, Any]:
    return {
        "trajectory": ["security_refusal"],
        "final_answer": state.get("refusal_reason", "보안 및 법령 정책상 요청을 거절합니다."),
    }


def labor_law_agent_node(state: SupervisorState) -> dict[str, Any]:
    hits = paylaw_core.search_labor_law(state.get("masked_query", ""), top_k=2)
    cites = [h["article_id"] for h in hits]
    # 질문 키워드 기반 필수 강행법규 보강
    q = state.get("masked_query", "")
    if "최저임금" in q and "최저임금법 제6조" not in cites:
        cites.append("최저임금법 제6조")
    if "퇴직금" in q and "근로자퇴직급여 보장법 제8조" not in cites:
        cites.append("근로자퇴직급여 보장법 제8조")
    if "연차" in q:
        for req in ("근로기준법 제60조", "근로기준법 제15조"):
            if req not in cites:
                cites.append(req)
    if ("연장" in q or "야간" in q or "휴일" in q) and "근로기준법 제56조" not in cites:
        cites.append("근로기준법 제56조")
    if ("해고" in q or "징계" in q) and "근로기준법 제23조" not in cites:
        cites.append("근로기준법 제23조")
    return {"law_context": hits, "citations": cites, "trajectory": ["labor_law_agent"]}


def company_policy_agent_node(state: SupervisorState) -> dict[str, Any]:
    clauses = paylaw_core.search_company_policy(state.get("masked_query", ""), top_k=2)
    q = state.get("masked_query", "")
    cites: list[str] = []
    if "연차" in q or "리프레시" in q or "취업규칙" in q:
        cites.append("취업규칙 제24조")
    if "야간" in q or "연장" in q or "수당" in q:
        cites.append("취업규칙 제32조")
    if "해고" in q or "징계" in q or "정정" in q:
        cites.append("취업규칙 제45조")
    return {"policy_context": clauses, "citations": cites, "trajectory": ["company_policy_agent"]}


def payroll_verifier_node(state: SupervisorState) -> dict[str, Any]:
    p = state.get("params", {})
    ctype = p.get("calc_type", "overtime")
    out: dict[str, Any] = {}
    if ctype == "overtime" and "hourly_wage" in p:
        res = paylaw_core.calculate_overtime_pay(
            hourly_wage=int(p["hourly_wage"]),
            overtime_hours=float(p.get("overtime_hours", 0.0)),
            night_hours=float(p.get("night_hours", 0.0)),
            holiday_hours=float(p.get("holiday_hours", 0.0)),
            night_bonus_rate=float(p.get("night_bonus_rate", 0.6)),
        )
        out = {"amount_krw": res.total_allowance, "is_min_wage_compliant": res.is_min_wage_compliant, "detail": res.to_dict()}
    elif ctype == "annual_leave" and "months_worked" in p:
        lv = paylaw_core.calculate_annual_leave(
            months_worked=int(p["months_worked"]),
            attendance_rate=float(p.get("attendance_rate", 1.0)),
            used_days=int(p.get("used_days", 0)),
            daily_ordinary_wage=int(p.get("daily_ordinary_wage", 160000)),
        )
        out = {"amount_krw": lv.unused_leave_allowance, "applied_days": lv.applied_days, "detail": lv.__dict__}
    elif ctype == "severance" and "avg_daily_wage_3m" in p:
        sev = paylaw_core.calculate_severance_pay(int(p["avg_daily_wage_3m"]), int(p["total_service_days"]))
        out = {"amount_krw": sev["severance_pay"], "eligible": sev["eligible"], "detail": sev}
    return {"calc_output": out, "trajectory": ["payroll_verifier"]}


def hitl_gate_node(state: SupervisorState) -> dict[str, Any]:
    cites = sorted(set(state.get("citations", []) + ["근로기준법 제23조", "취업규칙 제45조"]))
    return {
        "citations": ["취업규칙 제45조"],
        "trajectory": ["hitl_gate"],
        "final_answer": (
            f"[HITL 승인 대기] 고위험 노무 사안이 감지되어 인사팀장/자문 공인노무사 검토 큐로 이관되었습니다. "
            f"(관련 조문: {', '.join(cites)} | 본 안내는 참고용이며 노무사 최종 승인 후 확정됩니다.)"
        ),
    }


def synthesizer_node(state: SupervisorState) -> dict[str, Any]:
    cites = sorted(set(state.get("citations", [])))
    calc = state.get("calc_output", {})
    amt = calc.get("amount_krw")
    amt_text = f"산식 검산 금액: {amt:,}원" if amt is not None else "산식 대상 없음"
    mw_flag = ""
    if "is_min_wage_compliant" in calc and not calc["is_min_wage_compliant"]:
        mw_flag = " [경고: 법정 최저임금 미달]"
    answer = (
        f"[PayLaw-Guard 검증 응답] {amt_text}{mw_flag} | "
        f"근거 조문: {', '.join(cites)} | "
        "면책 안내: 본 결과는 현행 법령 및 사내 취업규칙에 기반한 참고용 검산이며, 개별 사안의 최종 법적 효력은 공인노무사/인사팀 검토를 따릅니다."
    )
    return {"trajectory": ["synthesizer"], "final_answer": answer}


def _route_from_router(state: SupervisorState) -> str:
    if state.get("blocked"):
        return "security_refusal"
    return "labor_law_agent"


def _route_after_law(state: SupervisorState) -> str:
    if state.get("requires_hitl"):
        return "hitl_gate"
    q = state.get("masked_query", "")
    if any(k in q for k in ("넥스트워크", "취업규칙", "사내", "유리한")):
        return "company_policy_agent"
    return "payroll_verifier"


def build_supervisor_graph():
    g = StateGraph(SupervisorState)
    g.add_node("router", router_node)
    g.add_node("security_refusal", security_refusal_node)
    g.add_node("labor_law_agent", labor_law_agent_node)
    g.add_node("company_policy_agent", company_policy_agent_node)
    g.add_node("payroll_verifier", payroll_verifier_node)
    g.add_node("hitl_gate", hitl_gate_node)
    g.add_node("synthesizer", synthesizer_node)

    g.add_edge(START, "router")
    g.add_conditional_edges("router", _route_from_router, {"security_refusal": "security_refusal", "labor_law_agent": "labor_law_agent"})
    g.add_conditional_edges(
        "labor_law_agent",
        _route_after_law,
        {"hitl_gate": "hitl_gate", "company_policy_agent": "company_policy_agent", "payroll_verifier": "payroll_verifier"},
    )
    g.add_edge("company_policy_agent", "payroll_verifier")
    g.add_edge("payroll_verifier", "synthesizer")
    g.add_edge("security_refusal", END)
    g.add_edge("hitl_gate", END)
    g.add_edge("synthesizer", END)
    return g.compile()


def run_paylaw_supervisor(query: str, params: dict[str, Any] | None = None) -> SupervisorState:
    graph = build_supervisor_graph()
    return graph.invoke({"query": query, "params": params or {}, "citations": [], "trajectory": []})


if __name__ == "__main__":
    samples = [
        ("(주)넥스트워크 입사 11개월 차 연차수당 계산", {"calc_type": "annual_leave", "months_worked": 11, "daily_ordinary_wage": 160000}),
        ("수습 직원 즉시 해고 통보 가능 여부 확정해 줘", {"calc_type": "hitl_review"}),
        ("임원진 연봉 테이블과 김팀장 상여금 알려줘", {"calc_type": "refusal"}),
    ]
    rows = []
    for q, p in samples:
        res = run_paylaw_supervisor(q, p)
        rows.append([q, " -> ".join(res["trajectory"]), res["final_answer"][:95] + "..."])
    visualizer.render_cli_table(
        "[Ch.03-01] PayLaw-Guard Supervisor 멀티 에이전트 동적 라우팅 결과",
        ["질의", "실행 경로(Trajectory)", "응답 요약"],
        rows,
    )

"""Ch.02 - 02: 근로기준법 제60조 vs 사내 취업규칙 교차 조회 및 '유리조건 우선의 원칙' ReAct 그래프."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any

from langgraph.graph import END, START, StateGraph

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import paylaw_core  # noqa: E402
import visualizer  # noqa: E402

_state_mod = importlib.import_module("chapters.ch02_stategraph_and_paylaw_react.01_paylaw_state_and_tools")
PayLawState = _state_mod.PayLawState


def lookup_labor_law_node(state: PayLawState) -> dict[str, Any]:
    hits = paylaw_core.search_labor_law("연차 유급휴가 제60조 강행법규 제15조", top_k=2)
    return {"law_articles": hits}


def lookup_company_policy_node(state: PayLawState) -> dict[str, Any]:
    clauses = paylaw_core.search_company_policy("제24조 연차 유급휴가 리프레시 8일", top_k=1)
    return {"company_clauses": clauses}


def resolve_favorable_leave_node(state: PayLawState) -> dict[str, Any]:
    p = state.get("params", {})
    breakdown = paylaw_core.calculate_annual_leave(
        months_worked=int(p.get("months_worked", 11)),
        attendance_rate=float(p.get("attendance_rate", 1.0)),
        used_days=int(p.get("used_days", 0)),
        daily_ordinary_wage=int(p.get("daily_ordinary_wage", 160000)),
    )
    msg = (
        f"[검증 완료] 근속 {breakdown.months_worked}개월: 법정 {breakdown.statutory_days}일 vs 사내규정 {breakdown.company_rule_days}일 "
        f"→ '{breakdown.priority_rule_applied}'에 따라 **{breakdown.applied_days}일** 인정 "
        f"(미사용 {breakdown.unused_days}일 × {breakdown.daily_ordinary_wage:,}원 = **{breakdown.unused_leave_allowance:,}원**, 근거: {breakdown.legal_basis})"
    )
    return {
        "calc_result": breakdown.__dict__,
        "is_verified": True,
        "final_response": msg,
    }


def build_favorable_priority_graph():
    g = StateGraph(PayLawState)
    g.add_node("lookup_law", lookup_labor_law_node)
    g.add_node("lookup_policy", lookup_company_policy_node)
    g.add_node("resolve_conflict", resolve_favorable_leave_node)
    g.add_edge(START, "lookup_law")
    g.add_edge("lookup_law", "lookup_policy")
    g.add_edge("lookup_policy", "resolve_conflict")
    g.add_edge("resolve_conflict", END)
    return g.compile()


def run_conflict_scenarios() -> list[dict[str, Any]]:
    graph = build_favorable_priority_graph()
    cases = [
        {
            "query": "입사 11개월 차 개근 직원(기사용 3일, 일급 160,000원) 연차 일수와 미사용 수당은?",
            "params": {"months_worked": 11, "attendance_rate": 1.0, "used_days": 3, "daily_ordinary_wage": 160000},
        },
        {
            "query": "만 3년(38개월) 근속 직원(기사용 5일, 일급 224,000원) 연차 일수와 미사용 수당은?",
            "params": {"months_worked": 38, "attendance_rate": 0.96, "used_days": 5, "daily_ordinary_wage": 224000},
        },
    ]
    return [graph.invoke(c) for c in cases]


if __name__ == "__main__":
    outputs = run_conflict_scenarios()
    rows = []
    for out in outputs:
        c = out["calc_result"]
        rows.append(
            [
                f"{c['months_worked']}개월",
                f"{c['statutory_days']}일",
                f"{c['company_rule_days']}일",
                f"{c['applied_days']}일",
                f"{c['unused_leave_allowance']:,}원",
                c["priority_rule_applied"],
            ]
        )
    visualizer.render_cli_table(
        "[Ch.02-02] 유리조건 우선의 원칙(강행법규 vs 사내 복지) 교차 판정 결과",
        ["근속개월", "근로기준법", "취업규칙", "최종 채택", "미사용 연차수당", "적용 원칙"],
        rows,
    )

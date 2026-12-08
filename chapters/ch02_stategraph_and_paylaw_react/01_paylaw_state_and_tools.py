"""Ch.02 - 01: 도메인 특화 PayLawState 설계 및 누락 파라미터(근속개월·일급) 되묻기 제어 그래프."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import visualizer  # noqa: E402


class PayLawState(TypedDict, total=False):
    """Domain-specialized state schema for HR, Payroll, and Labor Law verification."""

    query: str
    query_type: Literal["payroll", "leave", "discipline"]
    params: dict[str, Any]
    missing_params: list[str]
    law_articles: list[dict[str, Any]]
    company_clauses: list[dict[str, str]]
    calc_result: dict[str, Any]
    guardrail_warnings: list[str]
    is_verified: bool
    final_response: str


REQUIRED_BY_TYPE: dict[str, tuple[str, ...]] = {
    "leave": ("months_worked", "daily_ordinary_wage"),
    "payroll": ("hourly_wage", "overtime_hours"),
    "discipline": ("incident_summary",),
}


def inspect_parameters_node(state: PayLawState) -> dict[str, Any]:
    qtype = state.get("query_type", "leave")
    provided = state.get("params", {})
    missing = [k for k in REQUIRED_BY_TYPE.get(qtype, ()) if provided.get(k) is None]
    return {"missing_params": missing}


def ask_clarification_node(state: PayLawState) -> dict[str, Any]:
    missing_str = ", ".join(state.get("missing_params", []))
    return {
        "is_verified": False,
        "final_response": f"[추가 정보 요청] 정확한 법령·급여 검산을 위해 다음 항목을 알려주세요: {missing_str}",
    }


def proceed_ready_node(state: PayLawState) -> dict[str, Any]:
    return {
        "is_verified": True,
        "final_response": f"[파라미터 검증 완료] 입력값 {state.get('params')} 기준으로 법령·취업규칙 교차 조회를 시작합니다.",
    }


def _route_on_params(state: PayLawState) -> Literal["clarify", "ready"]:
    return "clarify" if state.get("missing_params") else "ready"


def build_param_check_graph():
    g = StateGraph(PayLawState)
    g.add_node("inspect", inspect_parameters_node)
    g.add_node("clarify", ask_clarification_node)
    g.add_node("ready", proceed_ready_node)
    g.add_edge(START, "inspect")
    g.add_conditional_edges("inspect", _route_on_params, {"clarify": "clarify", "ready": "ready"})
    g.add_edge("clarify", END)
    g.add_edge("ready", END)
    return g.compile()


if __name__ == "__main__":
    app = build_param_check_graph()
    incomplete = app.invoke({"query": "내 미사용 연차수당 얼마야?", "query_type": "leave", "params": {"months_worked": 11}})
    complete = app.invoke(
        {"query": "11개월차 연차수당 계산", "query_type": "leave", "params": {"months_worked": 11, "daily_ordinary_wage": 160000}}
    )
    visualizer.render_cli_table(
        "[Ch.02-01] 필수 파라미터 완전성 검사 & 되묻기 분기 검증",
        ["시나리오", "누락 항목", "is_verified", "응답 메시지"],
        [
            ["일 통상임금 누락", str(incomplete["missing_params"]), str(incomplete["is_verified"]), incomplete["final_response"]],
            ["파라미터 완전 입력", str(complete["missing_params"]), str(complete["is_verified"]), complete["final_response"]],
        ],
    )

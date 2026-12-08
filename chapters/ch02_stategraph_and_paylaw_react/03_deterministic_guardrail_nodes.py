"""Ch.02 - 03: 최저임금(2026년 10,320원) 미달 및 주 52시간 경계값 결정론적 가드레일 노드."""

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


def payroll_calc_node(state: PayLawState) -> dict[str, Any]:
    p = state.get("params", {})
    res = paylaw_core.calculate_overtime_pay(
        hourly_wage=int(p["hourly_wage"]),
        overtime_hours=float(p.get("overtime_hours", 0.0)),
        night_hours=float(p.get("night_hours", 0.0)),
        holiday_hours=float(p.get("holiday_hours", 0.0)),
        night_bonus_rate=0.6,
    )
    return {"calc_result": res.to_dict()}


def deterministic_guardrail_node(state: PayLawState) -> dict[str, Any]:
    c = state["calc_result"]
    warnings: list[str] = []
    if not c["is_min_wage_compliant"]:
        warnings.append(
            f"최저임금법 제6조 위반: 입력 시급({c['hourly_wage']:,}원) < {c['min_wage_year']}년 법정 최저임금({c['min_wage_floor']:,}원)"
        )
    if not c["is_weekly_52h_compliant"]:
        warnings.append(
            f"근로기준법 제53조 위반: 주 총 근로시간({c['weekly_total_hours']}h) > 법정 상한(52.0h)"
        )
    return {
        "guardrail_warnings": warnings,
        "is_verified": len(warnings) == 0,
        "final_response": "PASS (법령 기준 충족)" if not warnings else " | ".join(warnings),
    }


def build_guardrail_graph():
    g = StateGraph(PayLawState)
    g.add_node("calc", payroll_calc_node)
    g.add_node("guardrail", deterministic_guardrail_node)
    g.add_edge(START, "calc")
    g.add_edge("calc", "guardrail")
    g.add_edge("guardrail", END)
    return g.compile()


if __name__ == "__main__":
    app = build_guardrail_graph()
    boundary_tests = [
        {"hourly_wage": 10319, "overtime_hours": 5.0, "holiday_hours": 0.0},
        {"hourly_wage": 10320, "overtime_hours": 5.0, "holiday_hours": 0.0},
        {"hourly_wage": 20000, "overtime_hours": 10.0, "holiday_hours": 5.0},
    ]
    rows = []
    for params in boundary_tests:
        out = app.invoke({"params": params})
        c = out["calc_result"]
        rows.append(
            [
                f"{c['hourly_wage']:,}원",
                f"{c['weekly_total_hours']}h",
                f"{c['total_allowance']:,}원",
                "VERIFIED" if out["is_verified"] else "BLOCKED/WARN",
                out["final_response"],
            ]
        )
    visualizer.render_cli_table(
        "[Ch.02-03] 결정론적 가드레일 노드 경계값(10,319원 vs 10,320원 / 52h) 테스트",
        ["통상시급", "주 총 근로", "산출 수당", "가드레일 판정", "상세 사유"],
        rows,
    )

"""Ch.07 - 02: 연장·야간·휴일수당, 퇴직금, 4대보험 공제액 1원 단위 파이썬 산식 교차 검산기."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import paylaw_core  # noqa: E402
import visualizer  # noqa: E402


def verify_payroll_math(calc_type: str, params: dict[str, Any], llm_claimed_krw: int) -> dict[str, Any]:
    """Cross-verify LLM-claimed KRW figure against deterministic Python payroll engine (0-KRW tolerance)."""
    if calc_type == "overtime":
        truth = paylaw_core.calculate_overtime_pay(
            hourly_wage=int(params["hourly_wage"]),
            overtime_hours=float(params.get("overtime_hours", 0.0)),
            night_hours=float(params.get("night_hours", 0.0)),
            holiday_hours=float(params.get("holiday_hours", 0.0)),
            night_bonus_rate=float(params.get("night_bonus_rate", 0.6)),
        ).total_allowance
    elif calc_type == "severance":
        truth = paylaw_core.calculate_severance_pay(
            avg_daily_wage_3m=int(params["avg_daily_wage_3m"]),
            total_service_days=int(params["total_service_days"]),
        )["severance_pay"]
    elif calc_type == "social_insurance":
        truth = paylaw_core.calculate_social_insurance_2026(int(params["gross_monthly_pay"]))["total_deduction"]
    else:
        raise ValueError(f"Unsupported calc_type: {calc_type}")

    diff = abs(llm_claimed_krw - truth)
    passed = diff == 0
    return {
        "calc_type": calc_type,
        "truth_krw": truth,
        "llm_claimed_krw": llm_claimed_krw,
        "diff_krw": diff,
        "passed": passed,
        "score": 1.0 if passed else 0.0,
    }


if __name__ == "__main__":
    cases = [
        ("연장18h·야간4h(60%) 정밀 일치", "overtime", {"hourly_wage": 20000, "overtime_hours": 18, "night_hours": 4, "night_bonus_rate": 0.6}, 588000),
        ("LLM 암산 10원 오차 적발", "overtime", {"hourly_wage": 20000, "overtime_hours": 18, "night_hours": 4, "night_bonus_rate": 0.6}, 588010),
        ("퇴직금(일15만·730일) 일치", "severance", {"avg_daily_wage_3m": 150000, "total_service_days": 730}, 9000000),
        ("4대보험(월400만) 근로자공제 일치", "social_insurance", {"gross_monthly_pay": 4000000}, 376163),
    ]
    rows = []
    for title, ctype, p, claimed in cases:
        v = verify_payroll_math(ctype, p, claimed)
        rows.append([title, f"{v['truth_krw']:,}원", f"{v['llm_claimed_krw']:,}원", f"{v['diff_krw']:,}원", f"{v['score']:.1f}"])
    visualizer.render_cli_table(
        "[Ch.07-02] 1원 단위 파이썬 산식 교차 검증 (오차 허용치 = 0원)",
        ["검산 시나리오", "산식 엔진 정답", "LLM 기재 금액", "오차(원)", "Langfuse Score"],
        rows,
    )

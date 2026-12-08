"""Ch.01 - 03: RunnableLambda 결정론적 급여 산식 + 파이프(|) 체인 + batch 전 직원 수당 검산 리포트."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from langchain_core.runnables import RunnableLambda
from pydantic import BaseModel, Field

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import config  # noqa: E402
import paylaw_core  # noqa: E402
import visualizer  # noqa: E402


class PayrollVerificationReport(BaseModel):
    """Structured JSON output enforced at the end of the Ch.01 LCEL Runnable pipeline."""

    emp_id: str
    grade: str
    masked_note: str
    overtime_pay_krw: int
    night_pay_krw: int
    holiday_pay_krw: int
    total_allowance_krw: int
    applied_night_bonus_rate: float
    is_min_wage_compliant: bool
    is_weekly_52h_compliant: bool
    citations: list[str] = Field(default_factory=list)
    disclaimer: str


def _preprocess_and_mask(record: dict[str, Any]) -> dict[str, Any]:
    raw_note = record.get("note", f"{record['name']} 직원 월간 초과근무 정산 요청")
    masked_note, _ = paylaw_core.mask_pii(raw_note)
    return {**record, "masked_note": masked_note}


def _compute_deterministic_allowances(record: dict[str, Any]) -> dict[str, Any]:
    # (주)넥스트워크 취업규칙 제32조 야간 60% 유리조건 자동 반영
    breakdown = paylaw_core.calculate_overtime_pay(
        hourly_wage=int(record["hourly_wage"]),
        overtime_hours=float(record.get("overtime_hours", 0.0)),
        night_hours=float(record.get("night_hours", 0.0)),
        holiday_hours=float(record.get("holiday_hours", 0.0)),
        night_bonus_rate=0.6,
    )
    return {**record, "calc": breakdown}


def _to_structured_report(record: dict[str, Any]) -> PayrollVerificationReport:
    c: paylaw_core.OvertimeBreakdown = record["calc"]
    return PayrollVerificationReport(
        emp_id=record["emp_id"],
        grade=record["grade"],
        masked_note=record["masked_note"],
        overtime_pay_krw=c.overtime_pay,
        night_pay_krw=c.night_pay,
        holiday_pay_krw=c.holiday_pay,
        total_allowance_krw=c.total_allowance,
        applied_night_bonus_rate=c.applied_night_bonus_rate,
        is_min_wage_compliant=c.is_min_wage_compliant,
        is_weekly_52h_compliant=c.is_weekly_52h_compliant,
        citations=c.legal_basis,
        disclaimer="본 리포트는 근로기준법 제56조 및 사내 취업규칙 제32조 기반 자동 검산 결과이며 최종 지급 전 인사팀 확인이 필요합니다.",
    )


def build_payroll_verification_chain():
    """Build LCEL pipe (`|`) chain combining PII masking, deterministic math, and Pydantic structuring."""
    return (
        RunnableLambda(_preprocess_and_mask)
        | RunnableLambda(_compute_deterministic_allowances)
        | RunnableLambda(_to_structured_report)
    )


def run_batch_verification() -> list[PayrollVerificationReport]:
    employees = json.loads((config.RAW_DATAS_DIR / "hr_employees_sample.json").read_text(encoding="utf-8"))
    chain = build_payroll_verification_chain()
    return chain.batch(employees)


if __name__ == "__main__":
    reports = run_batch_verification()
    rows = [
        [
            r.emp_id,
            r.grade,
            f"{r.overtime_pay_krw:,}원",
            f"{r.night_pay_krw:,}원 (60%)",
            f"{r.holiday_pay_krw:,}원",
            f"{r.total_allowance_krw:,}원",
            "PASS" if (r.is_min_wage_compliant and r.is_weekly_52h_compliant) else "WARN(52h초과)",
        ]
        for r in reports
    ]
    visualizer.render_cli_table(
        "[Ch.01-03] RunnableLambda.batch() 임직원 초과근무 수당 정밀 검산",
        ["사번", "직급", "연장수당(1.5x)", "야간가산(0.6x)", "휴일수당(1.5/2.0x)", "수당 합계", "법령 준수"],
        rows,
    )

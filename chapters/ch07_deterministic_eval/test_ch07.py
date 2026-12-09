"""Ch.07 완료 기준 테스트: <1ms 결정론적 검산 및 오계산 주입 시 score=0 + 오류 comment가 trace_id에 기록됨을 검증."""

from __future__ import annotations

from chapters.ch07_deterministic_eval.gateway_score_reporter import (
    _SCORE_LEDGER,
    evaluate_and_report_gateway_response,
    get_recorded_scores,
)
from chapters.ch07_deterministic_eval.math_verifier import verify_payroll_audit_report
from shared.schemas import STANDARD_DISCLAIMER, LawReference, PayrollAuditReport


def test_ch07_valid_report_passes_under_1ms() -> None:
    params = {
        "case_type": "overtime",
        "hourly_wage": 20_000,
        "overtime_hours": 18.0,
        "night_hours": 4.0,
        "holiday_hours": 0.0,
        "apply_company_comparison": True,
    }
    # 연장 18h × 20,000 × 1.5 = 540,000 + 야간 4h × 20,000 × 0.6(사내 유리) = 48,000 -> 총 588,000원
    report = PayrollAuditReport(
        query_type="급여수당",
        base_hourly_wage=20_000,
        calculated_amount=588_000,
        applied_rule="사내취업규칙",
        references=[
            LawReference(source="근로기준법", article="제56조", summary="연장근로 1.5배"),
            LawReference(source="사내취업규칙", article="취업규칙 제15조", summary="야간근로 0.6배 가산"),
        ],
        explanation="총 가산수당은 588,000원입니다.",
        requires_hr_approval=False,
        disclaimer=STANDARD_DISCLAIMER,
    )

    res = verify_payroll_audit_report(report, params)
    assert res["passed"] is True
    assert res["math_accuracy"] == 1
    assert res["schema_valid"] == 1
    assert res["citation_valid"] == 1
    assert res["disclaimer_valid"] == 1
    assert res["elapsed_ms"] < 1.0


def test_ch07_miscalculated_response_logs_score_zero_and_comment_to_trace_id() -> None:
    _SCORE_LEDGER.clear()
    trace_id = "f1e2d3c4b5a697887766554433221100"
    obs_id = "abcdef0123456789"
    params = {
        "case_type": "overtime",
        "hourly_wage": 20_000,
        "overtime_hours": 10.0,
        "night_hours": 0.0,
        "holiday_hours": 0.0,
        "apply_company_comparison": False,
    }
    # 정답은 300,000원인데 의도적으로 1원 틀린 299,999원 응답 주입!
    wrong_report = PayrollAuditReport(
        query_type="급여수당",
        base_hourly_wage=20_000,
        calculated_amount=299_999,
        applied_rule="근로기준법",
        references=[LawReference(source="근로기준법", article="제56조", summary="연장 1.5배")],
        explanation="산정 금액은 299,999원입니다.",
        requires_hr_approval=False,
        disclaimer=STANDARD_DISCLAIMER,
    )

    result = evaluate_and_report_gateway_response(
        response_headers={
            "Langfuse-Trace-Id": trace_id,
            "Langfuse-Observation-Id": obs_id,
        },
        raw_report=wrong_report,
        expected_params=params,
    )
    assert result["verification"]["passed"] is False
    assert result["verification"]["math_accuracy"] == 0
    assert result["verification"]["diff_krw"] == -1

    recorded = get_recorded_scores(trace_id)
    math_entry = next(s for s in recorded if s["name"] == "math_accuracy")
    schema_entry = next(s for s in recorded if s["name"] == "schema_valid")

    assert math_entry["traceId"] == trace_id
    assert math_entry["observationId"] == obs_id
    assert math_entry["value"] == 0.0
    assert "300,000원" in math_entry["comment"]
    assert "299,999원" in math_entry["comment"]
    assert schema_entry["value"] == 1.0

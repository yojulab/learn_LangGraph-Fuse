"""Ch.09 완료 기준 테스트: Judge 캘리브레이션 일치율 >= 85% 및 도구 오호출 실패 단계 자동 식별 검증."""

from __future__ import annotations

from chapters.ch09_judge_reasoning.calibrate_judge import run_judge_calibration
from chapters.ch09_judge_reasoning.reasoning_debugger import diagnose_failed_trace


def test_ch09_judge_calibration_exceeds_85_percent_and_high_kappa() -> None:
    result = run_judge_calibration()
    assert result["total_samples"] == 20
    assert result["agreement_rate"] >= 0.85
    assert result["cohens_kappa"] >= 0.70


def test_ch09_reasoning_debugger_identifies_tool_misselection_and_arg_error() -> None:
    tool_fail_trace = {
        "trace_id": "tr-tool-wrong",
        "content_blocks": [
            {
                "type": "reasoning",
                "summary": [{"text": "연차 일수 계산 질문이지만 연장수당 계산기를 먼저 호출한다."}],
            }
        ],
        "expected": {"intent": "annual_leave", "tool": "calc_annual_leave"},
        "execution_steps": [
            {"stage": "질문수신", "status": "ok", "detail": {}},
            {"stage": "의도분류", "status": "ok", "detail": {"predicted_intent": "annual_leave"}},
            {"stage": "도구선택", "status": "ok", "detail": {"selected_tool": "calc_overtime_pay"}},
        ],
    }
    diag1 = diagnose_failed_trace(tool_fail_trace)
    assert diag1["failed_stage"] == "도구선택"
    assert diag1["stage_index"] == 3
    assert diag1["taxonomy"] == "TOOL_MISSELECTION"
    assert "연장수당 계산기" in diag1["reasoning_evidence"]

    arg_fail_trace = {
        "trace_id": "tr-arg-wrong",
        "content_blocks": [
            {"type": "reasoning", "summary": [{"text": "2027년 질문인데 year=2026으로 호출함."}]}
        ],
        "expected": {"intent": "minimum_wage", "tool": "check_minimum_wage", "tool_args": {"year": 2027}},
        "execution_steps": [
            {"stage": "질문수신", "status": "ok", "detail": {}},
            {"stage": "의도분류", "status": "ok", "detail": {"predicted_intent": "minimum_wage"}},
            {"stage": "도구선택", "status": "ok", "detail": {"selected_tool": "check_minimum_wage"}},
            {"stage": "인자생성", "status": "ok", "detail": {"tool_args": {"year": 2026}}},
        ],
    }
    diag2 = diagnose_failed_trace(arg_fail_trace)
    assert diag2["failed_stage"] == "인자생성"
    assert diag2["stage_index"] == 4
    assert diag2["taxonomy"] == "ARGUMENT_EXTRACTION_ERROR"

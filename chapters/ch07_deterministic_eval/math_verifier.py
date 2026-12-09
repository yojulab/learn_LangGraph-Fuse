"""Ch.07 결정론적 로직·산식 1원 단위 검산기 (`math_verifier.py`).

`PayrollAuditReport`의 스키마 무결성, `calculated_amount` 1원 단위 정확도,
필수 조문 정규식(`제\\d+조`), 법적 면책 문구 포함 여부를 1ms 미만(< 1ms)에 검증한다.
"""

from __future__ import annotations

import re
import time
from typing import Any

from pydantic import ValidationError

from shared.payroll_engine import resolve_favorable_payroll_case
from shared.schemas import PayrollAuditReport

ARTICLE_REGEX = re.compile(r"제\s*\d+\s*조")
DISCLAIMER_KEYWORDS = ("참고", "유권해석", "법적 효력", "노무사", "HR")


def verify_payroll_audit_report(
    raw_report: PayrollAuditReport | dict[str, Any],
    expected_params: dict[str, Any],
) -> dict[str, Any]:
    """구조화 응답을 산식 엔진 정답과 1원 단위로 대조하고 스키마·조문·면책 문구를 검증한다."""
    t0 = time.perf_counter()
    errors: list[str] = []

    if isinstance(raw_report, PayrollAuditReport):
        report = raw_report
        schema_valid = 1
    else:
        try:
            report = PayrollAuditReport.model_validate(raw_report)
            schema_valid = 1
        except ValidationError as exc:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            msg = f"Pydantic 스키마 검증 실패: {exc.errors()[0]['msg']}"
            return {
                "schema_valid": 0,
                "math_accuracy": 0,
                "citation_valid": 0,
                "disclaimer_valid": 0,
                "passed": False,
                "expected_amount": None,
                "actual_amount": None,
                "diff_krw": None,
                "elapsed_ms": round(elapsed_ms, 4),
                "errors": [msg],
                "comment": msg,
            }

    truth = resolve_favorable_payroll_case(expected_params)
    expected_amount = int(truth["calculated_amount"])
    actual_amount = int(report.calculated_amount)
    diff_krw = actual_amount - expected_amount

    math_accuracy = 1 if diff_krw == 0 else 0
    if not math_accuracy:
        errors.append(
            f"수치 불일치(1원 단위 검산 실패): 기대값={expected_amount:,}원, 응답값={actual_amount:,}원 (오차={diff_krw:+,}원)"
        )

    has_article = all(bool(ARTICLE_REGEX.search(ref.article)) for ref in report.references)
    citation_valid = 1 if (report.references and has_article) else 0
    if not citation_valid:
        errors.append("법령/취업규칙 조문 번호 정규식(제\\d+조) 누락 또는 형식 위반")

    has_disclaimer = any(kw in report.disclaimer for kw in DISCLAIMER_KEYWORDS)
    disclaimer_valid = 1 if has_disclaimer else 0
    if not disclaimer_valid:
        errors.append("필수 법적 효력 면책(Disclaimer) 문구 누락")

    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    passed = bool(schema_valid and math_accuracy and citation_valid and disclaimer_valid)
    comment = "결정론적 산식·스키마·조문·면책 검증 100% 통과" if passed else " | ".join(errors)

    return {
        "schema_valid": schema_valid,
        "math_accuracy": math_accuracy,
        "citation_valid": citation_valid,
        "disclaimer_valid": disclaimer_valid,
        "passed": passed,
        "expected_amount": expected_amount,
        "actual_amount": actual_amount,
        "diff_krw": diff_krw,
        "elapsed_ms": round(elapsed_ms, 4),
        "errors": errors,
        "comment": comment,
    }

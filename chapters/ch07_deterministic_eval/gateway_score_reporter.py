"""Ch.07 AI Gateway 응답 헤더 기반 Langfuse Score API 리포터 (`gateway_score_reporter.py`).

AI Gateway HTTP 응답 헤더에서 `langfuse-trace-id`와 `langfuse-observation-id`를 추출하여
Langfuse Score API(`/api/public/scores`)로 `math_accuracy`(0/1)와 `schema_valid`(0/1) 및 오류 사유(`comment`)를 전송한다.
"""

from __future__ import annotations

import base64
import os
from typing import Any, Mapping

import httpx

import visualizer
from chapters.ch07_deterministic_eval.math_verifier import verify_payroll_audit_report
from shared.schemas import STANDARD_DISCLAIMER, LawReference, PayrollAuditReport

_SCORE_LEDGER: list[dict[str, Any]] = []


def extract_langfuse_ids_from_headers(headers: Mapping[str, str]) -> tuple[str, str | None]:
    """HTTP 응답 헤더(대소문자 무관)에서 `langfuse-trace-id`와 `langfuse-observation-id`를 추출한다."""
    lowered = {k.lower(): v for k, v in headers.items()}
    trace_id = lowered.get("langfuse-trace-id", "").strip()
    if not trace_id:
        raise KeyError("Missing required 'langfuse-trace-id' in AI Gateway response headers")
    obs_id = lowered.get("langfuse-observation-id", "").strip() or None
    return trace_id, obs_id


def post_score_to_langfuse(
    *,
    trace_id: str,
    observation_id: str | None,
    name: str,
    value: float | int,
    comment: str,
) -> dict[str, Any]:
    """Langfuse Public Score API(`/api/public/scores`)로 점수를 전송하고 로컬 원장에도 기록한다."""
    payload: dict[str, Any] = {
        "traceId": trace_id,
        "name": name,
        "value": float(value),
        "dataType": "NUMERIC",
        "comment": comment,
    }
    if observation_id:
        payload["observationId"] = observation_id

    remote_ok = False
    host = os.getenv("LANGFUSE_HOST", "http://localhost:3000").rstrip("/")
    pub = os.getenv("LANGFUSE_PUBLIC_KEY", "")
    sec = os.getenv("LANGFUSE_SECRET_KEY", "")
    if pub and sec:
        token = base64.b64encode(f"{pub}:{sec}".encode("utf-8")).decode("ascii")
        try:
            resp = httpx.post(
                f"{host}/api/public/scores",
                headers={"Authorization": f"Basic {token}", "Content-Type": "application/json"},
                json=payload,
                timeout=1.5,
            )
            remote_ok = resp.status_code in (200, 201)
        except Exception:
            remote_ok = False

    record = {**payload, "remote_sent": remote_ok}
    _SCORE_LEDGER.append(record)
    return record


def evaluate_and_report_gateway_response(
    *,
    response_headers: Mapping[str, str],
    raw_report: PayrollAuditReport | dict[str, Any],
    expected_params: dict[str, Any],
) -> dict[str, Any]:
    """Gateway 응답 헤더와 리포트를 검증한 뒤 `math_accuracy`·`schema_valid` Score를 Langfuse에 즉시 기록한다."""
    trace_id, observation_id = extract_langfuse_ids_from_headers(response_headers)
    verification = verify_payroll_audit_report(raw_report, expected_params)

    math_score = post_score_to_langfuse(
        trace_id=trace_id,
        observation_id=observation_id,
        name="math_accuracy",
        value=verification["math_accuracy"],
        comment=verification["comment"],
    )
    schema_score = post_score_to_langfuse(
        trace_id=trace_id,
        observation_id=observation_id,
        name="schema_valid",
        value=verification["schema_valid"],
        comment=verification["comment"],
    )
    return {
        "trace_id": trace_id,
        "observation_id": observation_id,
        "verification": verification,
        "scores_posted": [math_score, schema_score],
    }


def get_recorded_scores(trace_id: str | None = None) -> list[dict[str, Any]]:
    if trace_id is None:
        return list(_SCORE_LEDGER)
    return [s for s in _SCORE_LEDGER if s["traceId"] == trace_id]


def main() -> None:
    _SCORE_LEDGER.clear()
    params = {"case_type": "overtime", "hourly_wage": 20000, "overtime_hours": 10.0, "night_hours": 0.0, "holiday_hours": 0.0, "apply_company_comparison": False}

    ok_report = PayrollAuditReport(
        query_type="급여수당",
        base_hourly_wage=20000,
        calculated_amount=300_000,
        applied_rule="근로기준법",
        references=[LawReference(source="근로기준법", article="제56조", summary="연장근로 1.5배 가산")],
        explanation="정상 계산(300,000원)",
        requires_hr_approval=False,
        disclaimer=STANDARD_DISCLAIMER,
    )
    bad_report = ok_report.model_copy(update={"calculated_amount": 299_990})  # 10원 오차 주입

    r1 = evaluate_and_report_gateway_response(
        response_headers={"langfuse-trace-id": "a" * 32, "langfuse-observation-id": "1" * 16},
        raw_report=ok_report,
        expected_params=params,
    )
    r2 = evaluate_and_report_gateway_response(
        response_headers={"langfuse-trace-id": "b" * 32, "langfuse-observation-id": "2" * 16},
        raw_report=bad_report,
        expected_params=params,
    )

    visualizer.render_cli_table(
        "Ch.07 1원 단위 결정론적 산식 검산 & Gateway 응답 헤더 Score 역전송",
        ["Trace ID", "소요 시간", "math_accuracy", "schema_valid", "Langfuse Score Comment"],
        [
            [
                r1["trace_id"][:12] + "...",
                f"{r1['verification']['elapsed_ms']:.4f} ms",
                str(r1["verification"]["math_accuracy"]),
                str(r1["verification"]["schema_valid"]),
                r1["verification"]["comment"],
            ],
            [
                r2["trace_id"][:12] + "...",
                f"{r2['verification']['elapsed_ms']:.4f} ms",
                str(r2["verification"]["math_accuracy"]),
                str(r2["verification"]["schema_valid"]),
                r2["verification"]["comment"],
            ],
        ],
    )
    visualizer.save_mermaid_html(
        "ch07_deterministic_eval.html",
        "Ch.07 결정론적 1원 단위 검산(<1ms) + Gateway 응답 헤더 Score API 연동",
        'flowchart LR\n'
        '  GW["AI Gateway 응답\\nlangfuse-trace-id 헤더"] --> V["math_verifier.py\\n(< 1ms 1원 단위 대조)"]\n'
        '  E["shared/payroll_engine.py"] --> V\n'
        '  V -- "POST /api/public/scores\\nmath_accuracy=0/1 + comment" --> LF["Langfuse Trace Score"]',
        note="LLM Judge에 비용을 쓰기 전, 1ms 미만의 결정론적 코드 검증기로 1원 오차·조문 누락·면책 누락을 즉시 잡아 해당 trace_id에 기록합니다.",
    )


if __name__ == "__main__":
    main()

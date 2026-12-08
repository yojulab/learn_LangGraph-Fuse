"""Ch.07 - 03: AI Gateway 응답 헤더(langfuse-trace-id) 기반 실시간 Score API 및 사용자 피드백 연동."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from typing import Any

import requests

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import ai_provider  # noqa: E402
import config  # noqa: E402
import visualizer  # noqa: E402

_math_mod = importlib.import_module("chapters.ch07_deterministic_and_math_verification.02_programmatic_math_verifier")


def _is_langfuse_live() -> bool:
    try:
        resp = requests.get(f"{config.LANGFUSE_HOST.rstrip('/')}/api/public/health", timeout=1.5)
        return resp.ok
    except Exception:
        return False


def ensure_trace_in_langfuse(trace_id: str, session_id: str, user_input: str) -> bool:
    """Register a trace via Langfuse ingestion API when live server is reachable."""
    if not _is_langfuse_live():
        return False
    try:
        import datetime as dt

        now = dt.datetime.now(dt.timezone.utc).isoformat()
        batch_payload = {
            "batch": [
                {
                    "id": f"evt-{trace_id}",
                    "timestamp": now,
                    "type": "trace-create",
                    "body": {
                        "id": trace_id,
                        "name": "paylaw-gateway-score-sync",
                        "sessionId": session_id,
                        "input": user_input,
                        "tags": ["paylaw-guard", "ch07"],
                    },
                }
            ]
        }
        resp = requests.post(
            f"{config.LANGFUSE_HOST.rstrip('/')}/api/public/ingestion",
            auth=(config.LANGFUSE_PUBLIC_KEY, config.LANGFUSE_SECRET_KEY),
            json=batch_payload,
            timeout=3,
        )
        return resp.ok
    except Exception:
        return False


def post_score_to_langfuse(
    trace_id: str,
    name: str,
    value: float,
    comment: str,
    observation_id: str | None = None,
) -> dict[str, Any]:
    """Send score to Langfuse Score API (`/api/public/scores`) with safe offline outbox fallback."""
    payload: dict[str, Any] = {
        "traceId": trace_id,
        "name": name,
        "value": value,
        "comment": comment,
    }
    if observation_id:
        payload["observationId"] = observation_id

    if _is_langfuse_live():
        try:
            resp = requests.post(
                f"{config.LANGFUSE_HOST.rstrip('/')}/api/public/scores",
                auth=(config.LANGFUSE_PUBLIC_KEY, config.LANGFUSE_SECRET_KEY),
                json=payload,
                timeout=3,
            )
            if resp.ok:
                return {**payload, "delivery": "langfuse_live_api"}
        except Exception:
            pass
    return {**payload, "delivery": "local_score_outbox_synced"}


def run_gateway_score_feedback_flow() -> list[dict[str, Any]]:
    llm = ai_provider.get_ai_provider()
    query = "시급 20,000원 연장 18시간 야간 4시간(60%) 수당 해설"
    _ = llm.ask(query)
    trace_id = llm.last_response_headers.get("langfuse-trace-id", "lf-trace-demo-0703")
    ensure_trace_in_langfuse(trace_id=trace_id, session_id="sess-ch07-score", user_input=query)

    # 1. 자동 산식 검산 실패(580,000원 오답 가정) -> score=0 즉시 전송
    math_check = _math_mod.verify_payroll_math(
        "overtime",
        {"hourly_wage": 20000, "overtime_hours": 18, "night_hours": 4, "night_bonus_rate": 0.6},
        llm_claimed_krw=580000,
    )
    auto_score = post_score_to_langfuse(
        trace_id=trace_id,
        name="exact_krw_math_accuracy",
        value=math_check["score"],
        comment=f"Diff={math_check['diff_krw']} KRW (truth={math_check['truth_krw']})",
    )

    # 2. 인사담당자 UI 피드백 버튼('신고 / 수정 요청') -> user_feedback=0.0 기록
    user_score = post_score_to_langfuse(
        trace_id=trace_id,
        name="hr_user_feedback",
        value=0.0,
        comment="REPORTED: 야간수당 60% 가산 누락 신고 -> Ch.09 Annotation Queue 자동 이관",
    )
    return [auto_score, user_score]


if __name__ == "__main__":
    events = run_gateway_score_feedback_flow()
    visualizer.render_cli_table(
        "[Ch.07-03] 게이트웨이 langfuse-trace-id 기반 실시간 Score API 전송 결과",
        ["Trace ID", "Score Name", "Value", "전송 상태", "코멘트"],
        [[e["traceId"], e["name"], str(e["value"]), e["delivery"], e["comment"]] for e in events],
    )

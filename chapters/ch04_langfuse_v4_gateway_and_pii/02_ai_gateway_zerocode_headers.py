"""Ch.04 - 02: Langfuse v4 AI Gateway Zero-Code 연동(OPENAI_BASE_URL) 및 표준 HTTP 헤더 주입 검증."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import ai_provider  # noqa: E402
import config  # noqa: E402
import paylaw_core  # noqa: E402
import visualizer  # noqa: E402


def run_gateway_zerocode_call(raw_query: str, session_id: str = "sess-paylaw-0402") -> dict[str, Any]:
    """Send masked HR query via AI Gateway URL with standardized Langfuse v4 headers."""
    masked_query, pii_stats = paylaw_core.mask_pii(raw_query)
    headers = paylaw_core.build_langfuse_v4_headers(
        session_id=session_id,
        environment="production",
        tags=["paylaw-guard", "zero-code-gateway", "payroll"],
        metadata={"dept": "HR_Payroll", "policy_year": config.ACTIVE_POLICY_YEAR, "pii_masked": sum(pii_stats.values())},
    )

    gateway_llm = ai_provider.get_ai_provider(
        provider="gateway" if config.AI_PROVIDER != "offline" else "offline",
        base_url=config.LANGFUSE_AI_GATEWAY_URL,
        extra_headers=headers,
    )
    response_text = gateway_llm.ask(masked_query, headers=headers)
    header_bytes = sum(len(f"{k}: {v}\r\n".encode("utf-8")) for k, v in headers.items())

    return {
        "gateway_url": config.LANGFUSE_AI_GATEWAY_URL,
        "gateway_mode": headers["x-langfuse-gateway-mode"],
        "ingestion_version": headers["x-langfuse-ingestion-version"],
        "header_bytes": header_bytes,
        "within_8kib_limit": header_bytes < 8192,
        "returned_trace_id": gateway_llm.last_response_headers.get("langfuse-trace-id", ""),
        "response_preview": response_text[:90],
    }


if __name__ == "__main__":
    out = run_gateway_zerocode_call("연장 12시간·야간 3시간 수당이 사내 규정에 맞는지 검산해 줘.")
    visualizer.render_cli_table(
        "[Ch.04-02] AI Gateway Zero-Code 호출 & 표준 HTTP 헤더 규격 검증",
        ["검증 항목", "결과 값"],
        [[k, str(v)] for k, v in out.items()],
    )

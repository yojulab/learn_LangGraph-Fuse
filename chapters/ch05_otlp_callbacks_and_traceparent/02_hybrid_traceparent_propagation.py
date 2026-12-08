"""Ch.05 - 02: W3C traceparent 헤더 전파를 통한 AI Gateway + 에이전트 내부 스팬 단일 Trace 병합."""

from __future__ import annotations

import secrets
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import paylaw_core  # noqa: E402
import visualizer  # noqa: E402


def merge_hybrid_trace(deduplicate_sdk_generation: bool = True) -> dict[str, Any]:
    """Simulate W3C traceparent propagation across Agent OTLP spans and AI Gateway Generation."""
    root_trace_id = secrets.token_hex(16)  # 32-hex W3C trace-id
    agent_span_id = secrets.token_hex(8)
    synth_node_span_id = secrets.token_hex(8)

    traceparent = paylaw_core.generate_w3c_traceparent(trace_id=root_trace_id, span_id=synth_node_span_id)
    gw_headers = paylaw_core.build_langfuse_v4_headers(
        session_id="sess-hybrid-0502",
        tags=["hybrid-traceparent"],
        traceparent=traceparent,
    )

    # 에이전트 OTLP 전송 스팬 목록
    otlp_exported = [
        {"trace_id": root_trace_id, "span_id": agent_span_id, "parent_id": None, "type": "AGENT", "source": "otlp_agent"},
        {"trace_id": root_trace_id, "span_id": secrets.token_hex(8), "parent_id": agent_span_id, "type": "RETRIEVER", "source": "otlp_agent"},
        {"trace_id": root_trace_id, "span_id": secrets.token_hex(8), "parent_id": agent_span_id, "type": "TOOL", "source": "otlp_agent"},
        {"trace_id": root_trace_id, "span_id": synth_node_span_id, "parent_id": agent_span_id, "type": "CHAIN", "source": "otlp_agent"},
    ]
    if not deduplicate_sdk_generation:
        otlp_exported.append(
            {"trace_id": root_trace_id, "span_id": secrets.token_hex(8), "parent_id": synth_node_span_id, "type": "GENERATION", "source": "otlp_sdk_duplicate"}
        )

    # AI Gateway가 traceparent를 파싱해 동일 trace_id & parent_id 아래에 기록한 GENERATION 스팬
    parts = gw_headers["traceparent"].split("-")
    gateway_span = {
        "trace_id": parts[1],
        "span_id": secrets.token_hex(8),
        "parent_id": parts[2],
        "type": "GENERATION",
        "source": "ai_gateway",
    }

    merged = [*otlp_exported, gateway_span]
    unique_traces = {s["trace_id"] for s in merged}
    gen_spans = [s for s in merged if s["type"] == "GENERATION"]

    return {
        "traceparent_header": traceparent,
        "total_merged_observations": len(merged),
        "unique_trace_id_count": len(unique_traces),
        "generation_span_count": len(gen_spans),
        "double_counting_prevented": len(gen_spans) == 1,
        "spans": merged,
    }


if __name__ == "__main__":
    res = merge_hybrid_trace(deduplicate_sdk_generation=True)
    visualizer.render_cli_table(
        "[Ch.05-02] W3C traceparent 하이브리드 단일 Trace 병합 & 중복 로깅 방지 검증",
        ["검증 항목", "결과"],
        [
            ["전파된 W3C traceparent", res["traceparent_header"]],
            ["병합된 총 Observation 수", str(res["total_merged_observations"])],
            ["고유 Trace ID 개수 (1이어야 성공)", str(res["unique_trace_id_count"])],
            ["GENERATION 스팬 수 (중복 방지 확인)", f"{res['generation_span_count']} (Double-Counting Prevented={res['double_counting_prevented']})"],
        ],
    )

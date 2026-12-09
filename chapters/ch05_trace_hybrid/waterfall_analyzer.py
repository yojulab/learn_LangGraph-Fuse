"""Ch.05 Langfuse Trace 워터폴 분석기 (`waterfall_analyzer.py`).

최근 Trace를 Langfuse Public API에서 조회(또는 로컬 하이브리드 실행 트리 사용)하여
노드별 지연 시간 워터폴(RAG vs Tool vs LLM TTFT/Generation)을 콘솔 표와 HTML로 출력한다.
"""

from __future__ import annotations

import base64
import os
from typing import Any

import httpx

import visualizer
from chapters.ch05_trace_hybrid.hybrid_tracing import run_hybrid_traced_payroll_flow


def fetch_latest_trace_from_langfuse(trace_id: str | None = None) -> dict[str, Any] | None:
    """실행 중인 Langfuse 서버에서 최근 Trace 상세를 조회한다 (미연결 시 None 반환)."""
    host = os.getenv("LANGFUSE_HOST", "http://localhost:3000").rstrip("/")
    pub = os.getenv("LANGFUSE_PUBLIC_KEY", "")
    sec = os.getenv("LANGFUSE_SECRET_KEY", "")
    if not (pub and sec):
        return None

    token = base64.b64encode(f"{pub}:{sec}".encode("utf-8")).decode("ascii")
    headers = {"Authorization": f"Basic {token}"}
    try:
        if trace_id:
            resp = httpx.get(f"{host}/api/public/traces/{trace_id}", headers=headers, timeout=2.0)
            if resp.status_code == 200:
                return resp.json()
        resp = httpx.get(f"{host}/api/public/traces?limit=1", headers=headers, timeout=2.0)
        if resp.status_code == 200:
            data = resp.json().get("data", [])
            if data:
                tid = data[0]["id"]
                detail = httpx.get(f"{host}/api/public/traces/{tid}", headers=headers, timeout=2.0)
                if detail.status_code == 200:
                    return detail.json()
    except Exception:
        return None
    return None


def build_waterfall_rows(trace_bundle: dict[str, Any]) -> list[list[str]]:
    """Observation 목록을 콘솔 타임라인 바(`[░░████░░]`)가 포함된 워터폴 행으로 변환한다."""
    observations = trace_bundle["observations"]
    total_ms = max(float(observations[0]["duration_ms"]), 0.01)
    bar_width = 20
    rows: list[list[str]] = []

    for obs in observations:
        start_ms = float(obs.get("start_offset_ms", 0.0))
        dur_ms = float(obs.get("duration_ms", 0.0))
        share_pct = min(100.0, (dur_ms / total_ms) * 100.0)

        left = min(bar_width - 1, int(round((start_ms / total_ms) * bar_width)))
        span_cells = max(1, int(round((dur_ms / total_ms) * bar_width)))
        right = max(0, bar_width - left - span_cells)
        bar = "░" * left + "█" * min(span_cells, bar_width - left) + "░" * right

        ttft_note = f"{obs['ttft_ms']:.2f} ms" if "ttft_ms" in obs else "-"
        indent = "" if obs["parent_id"] is None else "└─ "
        rows.append(
            [
                f"{indent}{obs['name']}",
                obs["type"],
                obs["category"],
                f"{start_ms:.2f} ms",
                ttft_note,
                f"{dur_ms:.2f} ms ({share_pct:.1f}%)",
                f"[{bar}]",
            ]
        )
    return rows


def main() -> None:
    hybrid_bundle = run_hybrid_traced_payroll_flow()
    _ = fetch_latest_trace_from_langfuse(hybrid_bundle["trace_id"])
    rows = build_waterfall_rows(hybrid_bundle)

    visualizer.render_cli_table(
        f"Ch.05 하이브리드 단일 Trace 워터폴 (trace_id={hybrid_bundle['trace_id'][:16]}... · LLM Generation={hybrid_bundle['llm_generation_count']}건)",
        ["Observation 트리", "유형", "구분", "시작 오프셋", "LLM TTFT", "소요 시간 (비중)", "워터폴 타임라인"],
        rows,
    )
    visualizer.save_mermaid_html(
        "ch05_trace_hybrid.html",
        "Ch.05 OTLP v4 + W3C traceparent 하이브리드 단일 Trace 병합",
        'flowchart TD\n'
        '  T["Trace (32-hex ID)"] --> G["Graph Span: paylaw_graph_execution\\n(OTLP x-langfuse-ingestion-version=4)"]\n'
        '  G --> R["Tool/RAG Span: policy_and_law_rag_span"]\n'
        '  G --> P["Tool Span: payroll_engine_tool_span"]\n'
        '  G -- "W3C traceparent 전파" --> L["Gateway Generation: ai-gateway-generation\\n(중복 langfuse.openai 래퍼 0건)"]',
        note="앱 내부 OTLP Span과 중앙 AI Gateway의 LLM Generation이 W3C traceparent 하나로 병합되어 워터폴 병목 분석이 가능해집니다.",
    )


if __name__ == "__main__":
    main()

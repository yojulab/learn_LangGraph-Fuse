"""Ch.05 완료 기준 테스트: OTLP v4 헤더, W3C traceparent 단일 Trace 병합, 중복 Generation 0건 확인."""

from __future__ import annotations

import ast
from pathlib import Path

from chapters.ch05_trace_hybrid.hybrid_tracing import run_hybrid_traced_payroll_flow
from chapters.ch05_trace_hybrid.waterfall_analyzer import build_waterfall_rows
from dockers.gateway_service import _RECENT_TRACES


def test_ch05_no_duplicate_langfuse_openai_wrapper_imported() -> None:
    src = (Path(__file__).resolve().parent / "hybrid_tracing.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            assert node.module != "langfuse.openai"
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name != "langfuse.openai"


def test_ch05_hybrid_trace_merges_graph_tool_and_single_gateway_generation() -> None:
    _RECENT_TRACES.clear()
    bundle = run_hybrid_traced_payroll_flow(hourly_wage=20_000, overtime_hours=10.0, night_hours=4.0)

    # 1. OTLP v4 필수 헤더 검증
    headers_lower = {k.lower(): v for k, v in bundle["otlp_headers"].items()}
    assert headers_lower.get("x-langfuse-ingestion-version") == "4"

    # 2. W3C traceparent 전파로 앱 Trace ID와 AI Gateway Trace ID가 100% 일치
    assert len(bundle["trace_id"]) == 32
    assert bundle["trace_id"] == bundle["gateway_trace_id"]
    assert bundle["traceparent"].startswith(f"00-{bundle['trace_id']}-{bundle['graph_span_id']}-01")

    # 3. 중복 LLM Generation 없이 단일 트리 [Trace] -> [Graph Span] -> [RAG/Tool Span] + [Gateway Generation]
    assert bundle["llm_generation_count"] == 1
    obs = bundle["observations"]
    root = obs[0]
    children = obs[1:]
    assert root["name"] == "paylaw_graph_execution"
    assert root["parent_id"] is None
    assert all(child["parent_id"] == root["id"] for child in children)
    assert {c["category"] for c in children} == {"RAG", "TOOL", "LLM"}

    # Gateway 내부 기록에도 parent_observation_id가 Graph Span으로 정확히 연결됨
    assert _RECENT_TRACES[-1]["trace_id"] == bundle["trace_id"]
    assert _RECENT_TRACES[-1]["parent_observation_id"] == bundle["graph_span_id"]

    # 4. 워터폴 테이블 행 생성 확인
    rows = build_waterfall_rows(bundle)
    assert len(rows) == 4
    assert any("ai-gateway-generation" in r[0] for r in rows)

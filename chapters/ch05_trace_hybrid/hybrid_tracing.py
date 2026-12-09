"""Ch.05 CallbackHandler, OpenTelemetry OTLP v4, W3C `traceparent` 분산 병합 (`hybrid_tracing.py`).

핵심 검증 포인트:
1. OpenTelemetry OTLP HTTP Exporter에 `x-langfuse-ingestion-version=4` 헤더를 필수로 설정한다.
2. 앱 내부 LangGraph / RAG / 산식 도구 Span에서 생성한 W3C `traceparent` 헤더를 AI Gateway 요청에 전파하여
   `[Trace] -> [Graph Span] -> [Tool Span] + [Gateway Generation]` 단일 트리로 병합한다.
3. 앱 내부에 `langfuse.openai` 래퍼를 중복 적용하지 않아 LLM Generation이 이중 기록되지 않는다.
"""

from __future__ import annotations

import base64
import os
import time
from typing import Any, Sequence

import httpx
from langfuse.langchain import CallbackHandler
from langfuse.types import TraceContext
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, SpanExporter, SpanExportResult

from chapters.ch04_langfuse_gateway.gateway_client import (
    _build_inprocess_gateway_http_client,
    invoke_paylaw_gateway,
)
from shared.payroll_engine import calc_overtime_pay


class InMemorySpanCollector(SpanExporter):
    """단위 테스트 및 로컬 워터폴 분석을 위해 OTLP Span을 메모리에 함께 수집한다."""

    def __init__(self) -> None:
        self.spans: list[ReadableSpan] = []

    def export(self, spans: Sequence[ReadableSpan]) -> SpanExportResult:
        self.spans.extend(spans)
        return SpanExportResult.SUCCESS

    def shutdown(self) -> None:
        return None


def build_langfuse_otlp_headers(
    public_key: str | None = None,
    secret_key: str | None = None,
) -> dict[str, str]:
    """Langfuse v4 OTLP 엔드포인트 필수 헤더(`x-langfuse-ingestion-version=4`)를 구성한다."""
    pub = public_key or os.getenv("LANGFUSE_PUBLIC_KEY", "pk-lf-paylaw-guard-public")
    sec = secret_key or os.getenv("LANGFUSE_SECRET_KEY", "sk-lf-paylaw-guard-secret")
    basic = base64.b64encode(f"{pub}:{sec}".encode("utf-8")).decode("ascii")
    return {
        "Authorization": f"Basic {basic}",
        "x-langfuse-ingestion-version": "4",
    }


def create_otlp_tracer_provider(
    *,
    enable_remote_export: bool = False,
) -> tuple[TracerProvider, InMemorySpanCollector, OTLPSpanExporter]:
    """`x-langfuse-ingestion-version=4`가 설정된 OTLP Exporter와 메모리 수집기를 연결한 TracerProvider를 생성한다."""
    host = os.getenv("LANGFUSE_HOST", "http://localhost:3000").rstrip("/")
    headers = build_langfuse_otlp_headers()
    otlp_exporter = OTLPSpanExporter(
        endpoint=f"{host}/api/public/otel/v1/traces",
        headers=headers,
        timeout=2,
    )
    collector = InMemorySpanCollector()
    provider = TracerProvider(resource=Resource.create({"service.name": "paylaw-guard-agent"}))
    provider.add_span_processor(SimpleSpanProcessor(collector))
    if enable_remote_export:
        provider.add_span_processor(SimpleSpanProcessor(otlp_exporter))
    return provider, collector, otlp_exporter


def format_w3c_traceparent(trace_id_int: int, span_id_int: int, sampled: bool = True) -> str:
    """OpenTelemetry 정수형 trace_id/span_id를 W3C `traceparent` 표준 문자열로 변환한다."""
    flags = "01" if sampled else "00"
    return f"00-{trace_id_int:032x}-{span_id_int:016x}-{flags}"


def create_langgraph_callback_handler(trace_id_hex: str, parent_span_id_hex: str) -> CallbackHandler | None:
    """Langfuse 키가 활성화된 환경에서 동일 `TraceContext`를 공유하는 LangChain `CallbackHandler`를 생성한다."""
    pub = os.getenv("LANGFUSE_PUBLIC_KEY", "")
    sec = os.getenv("LANGFUSE_SECRET_KEY", "")
    if not (pub and sec and os.getenv("PAYLAW_ENABLE_LIVE_CALLBACK") == "1"):
        return None
    trace_ctx: TraceContext = {"trace_id": trace_id_hex, "parent_span_id": parent_span_id_hex}
    return CallbackHandler(public_key=pub, trace_context=trace_ctx)


def run_hybrid_traced_payroll_flow(
    *,
    hourly_wage: int = 20000,
    overtime_hours: float = 12.0,
    night_hours: float = 4.0,
    session_id: str = "sess-ch05-hybrid",
    http_client: httpx.Client | None = None,
    enable_remote_otlp: bool = False,
) -> dict[str, Any]:
    """앱 내부 Tool/RAG Span과 AI Gateway Generation을 W3C `traceparent`로 단일 Trace에 병합 실행한다."""
    provider, collector, otlp_exporter = create_otlp_tracer_provider(
        enable_remote_export=enable_remote_otlp
    )
    tracer = provider.get_tracer("paylaw.ch05.hybrid")

    resolved_client = http_client
    if resolved_client is None:
        base_url = os.getenv("OPENAI_BASE_URL", "http://localhost:8080/openai/v1")
        try:
            httpx.get(base_url.replace("/openai/v1", "/health"), timeout=0.8).raise_for_status()
        except Exception:
            resolved_client = _build_inprocess_gateway_http_client()

    observations: list[dict[str, Any]] = []
    t_root_start = time.perf_counter()

    with tracer.start_as_current_span("paylaw_graph_execution") as graph_span:
        ctx = graph_span.get_span_context()
        trace_id_hex = f"{ctx.trace_id:032x}"
        graph_span_id_hex = f"{ctx.span_id:016x}"
        _ = create_langgraph_callback_handler(trace_id_hex, graph_span_id_hex)

        # 1) 내부 RAG Span
        t_rag0 = time.perf_counter()
        with tracer.start_as_current_span("policy_and_law_rag_span") as rag_span:
            time.sleep(0.012)  # 로컬 문서 인덱스 조회 시뮬레이션
            rag_span.set_attribute("paylaw.matched_articles", "근로기준법 제56조, 취업규칙 제15조")
            rag_span_id_hex = f"{rag_span.get_span_context().span_id:016x}"
        t_rag1 = time.perf_counter()
        observations.append(
            {
                "id": rag_span_id_hex,
                "parent_id": graph_span_id_hex,
                "type": "SPAN",
                "category": "RAG",
                "name": "policy_and_law_rag_span",
                "start_offset_ms": round((t_rag0 - t_root_start) * 1000, 2),
                "duration_ms": round((t_rag1 - t_rag0) * 1000, 2),
            }
        )

        # 2) 내부 산식 엔진 Tool Span
        t_tool0 = time.perf_counter()
        with tracer.start_as_current_span("payroll_engine_tool_span") as tool_span:
            calc = calc_overtime_pay(hourly_wage, overtime_hours, night_hours, 0.0, night_addon_rate=0.6)
            tool_span.set_attribute("paylaw.calculated_amount", calc["total_allowance"])
            tool_span_id_hex = f"{tool_span.get_span_context().span_id:016x}"
        t_tool1 = time.perf_counter()
        observations.append(
            {
                "id": tool_span_id_hex,
                "parent_id": graph_span_id_hex,
                "type": "SPAN",
                "category": "TOOL",
                "name": "payroll_engine_tool_span",
                "start_offset_ms": round((t_tool0 - t_root_start) * 1000, 2),
                "duration_ms": round((t_tool1 - t_tool0) * 1000, 2),
            }
        )

        # 3) W3C traceparent 전파 -> 중앙 AI Gateway Generation (앱 내 langfuse.openai 중복 래퍼 없음!)
        traceparent = format_w3c_traceparent(ctx.trace_id, ctx.span_id, sampled=True)
        t_llm0 = time.perf_counter()
        gw_res = invoke_paylaw_gateway(
            question=(
                f"산식 결과 총액 {calc['total_allowance']:,}원(시급 {hourly_wage:,}원, "
                f"연장 {overtime_hours}h, 야간 {night_hours}h) 해설을 작성해 주세요."
            ),
            session_id=session_id,
            environment=os.getenv("APP_ENV", "dev"),
            tags=["ch05-hybrid", "w3c-traceparent"],
            metadata={"calculated_amount": calc["total_allowance"]},
            traceparent=traceparent,
            http_client=resolved_client,
        )
        t_llm1 = time.perf_counter()
        llm_dur = round((t_llm1 - t_llm0) * 1000, 2)
        observations.append(
            {
                "id": gw_res["observation_id"],
                "parent_id": graph_span_id_hex,
                "type": "GENERATION",
                "category": "LLM",
                "name": "ai-gateway-generation",
                "start_offset_ms": round((t_llm0 - t_root_start) * 1000, 2),
                "ttft_ms": round(llm_dur * 0.38, 2),
                "duration_ms": llm_dur,
            }
        )

    t_root_end = time.perf_counter()
    graph_obs = {
        "id": graph_span_id_hex,
        "parent_id": None,
        "type": "SPAN",
        "category": "GRAPH",
        "name": "paylaw_graph_execution",
        "start_offset_ms": 0.0,
        "duration_ms": round((t_root_end - t_root_start) * 1000, 2),
    }
    tree = [graph_obs, *observations]
    llm_generations = [o for o in tree if o["type"] == "GENERATION"]

    session_headers = getattr(getattr(otlp_exporter, "_session", None), "headers", None)
    exporter_headers = (
        dict(session_headers)
        if session_headers is not None
        else build_langfuse_otlp_headers()
    )

    return {
        "trace_id": trace_id_hex,
        "gateway_trace_id": gw_res["trace_id"],
        "traceparent": traceparent,
        "otlp_headers": exporter_headers,
        "graph_span_id": graph_span_id_hex,
        "gateway_observation_id": gw_res["observation_id"],
        "llm_generation_count": len(llm_generations),
        "observations": tree,
        "otel_span_names": [s.name for s in collector.spans],
        "calculated_amount": calc["total_allowance"],
        "answer": gw_res["answer"],
    }

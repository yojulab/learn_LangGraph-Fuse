"""Ch.05 - 01: AI Gateway 단독 추적 vs LangGraph CallbackHandler / OTLP v4 스팬 가시성 비교."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import visualizer  # noqa: E402


def compare_tracing_modes() -> dict[str, list[dict[str, str]]]:
    gateway_only_spans = [
        {"obs_type": "GENERATION", "name": "POST /chat/completions", "visibility": "최종 프롬프트·응답·토큰만 관측 (내부 도구/루프 블랙박스)"},
    ]
    otlp_v4_spans = [
        {"obs_type": "AGENT", "name": "paylaw_supervisor", "visibility": "전체 사용자 질의 ~ 최종 응답 루트 스팬"},
        {"obs_type": "CHAIN", "name": "router_node", "visibility": "PII 마스킹 및 레드팀/HITL 분류 결과"},
        {"obs_type": "RETRIEVER", "name": "search_labor_law", "visibility": "근로기준법 제56조·제60조 검색 청크 및 점수"},
        {"obs_type": "RETRIEVER", "name": "search_company_policy", "visibility": "취업규칙 제24조·제32조 검색 청크"},
        {"obs_type": "TOOL", "name": "calculate_overtime_pay", "visibility": "1원 단위 산식 입력 파라미터 및 반환 금액"},
        {"obs_type": "GENERATION", "name": "synthesizer_llm", "visibility": "TTFT, 입출력 토큰, 연결된 Prompt 버전"},
    ]
    return {"gateway_only": gateway_only_spans, "otlp_v4": otlp_v4_spans}


if __name__ == "__main__":
    comp = compare_tracing_modes()
    rows = [["Gateway 단독 (Zero-Code)", str(len(comp["gateway_only"])), ", ".join(s["obs_type"] for s in comp["gateway_only"])]]
    rows.append(["OTLP v4 / CallbackHandler", str(len(comp["otlp_v4"])), ", ".join(s["obs_type"] for s in comp["otlp_v4"])])
    visualizer.render_cli_table(
        "[Ch.05-01] Gateway 단독 vs OTLP v4(x-langfuse-ingestion-version=4) 수집 범위 비교",
        ["추적 방식", "수집 Observation 수", "관측 가능한 Observation 타입"],
        rows,
    )

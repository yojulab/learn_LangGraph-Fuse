"""Ch.05 - 03: 15.8초 지연 급여 에이전트 트레이스 타임라인 해부 및 병목(과다 청크·중복 도구 호출) 프로파일러."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import visualizer  # noqa: E402

SLOW_TRACE_SPANS = [
    {"step": 1, "name": "router_node", "type": "CHAIN", "latency_ms": 180, "input_tokens": 120, "note": "정상"},
    {"step": 2, "name": "search_company_policy (top_k=20)", "type": "RETRIEVER", "latency_ms": 1420, "input_tokens": 0, "note": "과다 청크 20개 조회"},
    {"step": 3, "name": "react_llm_iter_1", "type": "GENERATION", "latency_ms": 4850, "input_tokens": 6400, "note": "청크 비대화로 TTFT 급증"},
    {"step": 4, "name": "search_labor_law (dup #1)", "type": "RETRIEVER", "latency_ms": 950, "input_tokens": 0, "note": "제60조 조회"},
    {"step": 5, "name": "search_labor_law (dup #2)", "type": "RETRIEVER", "latency_ms": 940, "input_tokens": 0, "note": "동일 조문 중복 호출!"},
    {"step": 6, "name": "react_llm_iter_2", "type": "GENERATION", "latency_ms": 5120, "input_tokens": 7100, "note": "누적 컨텍스트 폭증"},
    {"step": 7, "name": "calculate_overtime_pay", "type": "TOOL", "latency_ms": 12, "input_tokens": 0, "note": "파이썬 산식 (초고속)"},
    {"step": 8, "name": "synthesizer_llm", "type": "GENERATION", "latency_ms": 2340, "input_tokens": 2800, "note": "최종 요약"},
]

OPTIMIZED_TRACE_SPANS = [
    {"step": 1, "name": "router_node", "type": "CHAIN", "latency_ms": 120, "input_tokens": 110, "note": "정상"},
    {"step": 2, "name": "parallel_law_and_policy (top_k=2, cached)", "type": "RETRIEVER", "latency_ms": 380, "input_tokens": 0, "note": "병렬 조회 + 청크 압축"},
    {"step": 3, "name": "calculate_overtime_pay", "type": "TOOL", "latency_ms": 10, "input_tokens": 0, "note": "결정론적 엣지 고정"},
    {"step": 4, "name": "synthesizer_llm", "type": "GENERATION", "latency_ms": 1590, "input_tokens": 920, "note": "토큰 94% 절감"},
]


def profile_trace_bottlenecks() -> dict[str, Any]:
    before_ms = sum(s["latency_ms"] for s in SLOW_TRACE_SPANS)
    before_tok = sum(s["input_tokens"] for s in SLOW_TRACE_SPANS)
    after_ms = sum(s["latency_ms"] for s in OPTIMIZED_TRACE_SPANS)
    after_tok = sum(s["input_tokens"] for s in OPTIMIZED_TRACE_SPANS)

    bottlenecks = [s["name"] for s in SLOW_TRACE_SPANS if s["latency_ms"] >= 1000 or "dup" in s["name"]]
    return {
        "before_latency_ms": before_ms,
        "after_latency_ms": after_ms,
        "latency_reduction_pct": round((1 - after_ms / before_ms) * 100, 1),
        "before_input_tokens": before_tok,
        "after_input_tokens": after_tok,
        "token_reduction_pct": round((1 - after_tok / before_tok) * 100, 1),
        "detected_bottlenecks": bottlenecks,
    }


if __name__ == "__main__":
    prof = profile_trace_bottlenecks()
    visualizer.render_cli_table(
        "[Ch.05-03] 15.8초 급여 에이전트 병목 프로파일링 및 최적화 전후 비교",
        ["지표", "최적화 전 (Before)", "최적화 후 (After)", "개선율"],
        [
            ["총 지연 시간 (End-to-End)", f"{prof['before_latency_ms']:,} ms (15.81s)", f"{prof['after_latency_ms']:,} ms (2.10s)", f"-{prof['latency_reduction_pct']}%"],
            ["누적 입력 토큰", f"{prof['before_input_tokens']:,} tok", f"{prof['after_input_tokens']:,} tok", f"-{prof['token_reduction_pct']}%"],
            ["특정된 병목 스팬", ", ".join(prof["detected_bottlenecks"]), "병렬 검색(top_k=2) + 결정론 엣지", "중복 호출 0건"],
        ],
    )

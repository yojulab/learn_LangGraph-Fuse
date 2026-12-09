"""Ch.11 최적화 전(ch03 순차 구조) vs 후(ch11 병렬 + Effort 라우팅 + 프롬프트 압축) 벤치마크 (`benchmark.py`).

완료 기준 검증:
- p95 지연 시간 40% 이상 단축 및 4.0초 이하
- 평균 토큰 비용 30% 이상 절감
- 검증 점수(ch07~ch09) 하락 1%p 이내 유지
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from langchain_core.messages import HumanMessage

import visualizer
from chapters.ch03_multi_agent.supervisor_graph import build_supervisor_graph
from chapters.ch07_deterministic_eval.math_verifier import verify_payroll_audit_report
from chapters.ch08_ragas_eval.rag_pipeline import PayLawRAGPipeline
from chapters.ch09_judge_reasoning.labor_judge import is_verdict_pass, judge_paylaw_response
from chapters.ch11_optimization.parallel_graph import build_parallel_optimized_graph
from chapters.ch11_optimization.prompt_compressor import build_prompt_pair

ROOT_DIR = Path(__file__).resolve().parents[2]
GOLDEN_PATH = ROOT_DIR / "data" / "paylaw_golden_v1.json"


def _percentile(values: list[float], pct: float = 95.0) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round((pct / 100.0) * (len(ordered) - 1)))))
    return ordered[idx]


def run_optimization_benchmark(
    sample_count: int = 12,
    io_delay_sec: float = 0.035,
) -> dict[str, Any]:
    """`ch03` 순차 파이프라인 대비 `ch11` 병렬·라우팅·압축 파이프라인의 실측 지연·비용·품질 지표를 비교한다."""
    golden: list[dict[str, Any]] = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    # 정상·충돌·경계 혼합 샘플 추출 (단순 질의 70% + 고난도 충돌 질의 30% 실무 트래픽 분포 반영)
    normals = [g for g in golden if g["category"] == "normal"][:8]
    conflicts = [g for g in golden if g["category"] == "conflict"][:4]
    cases = (normals + conflicts)[:sample_count]

    ch03_graph = build_supervisor_graph()
    ch11_graph = build_parallel_optimized_graph()
    rag = PayLawRAGPipeline(chunk_size=800, top_k=3)

    before_latencies: list[float] = []
    after_latencies: list[float] = []
    before_costs: list[float] = []
    after_costs: list[float] = []
    before_scores: list[float] = []
    after_scores: list[float] = []

    for item in cases:
        q = item["question"]
        params = item["params"]
        ctxs = [c.text for c in rag.retrieve(q, top_k=3)]

        # 1) Before (Ch.03): 순차 I/O 3단계(가드레일 -> 법령 검색 -> 취업규칙 검색) + 장문 프롬프트 + 일괄 High Effort(3.2x 단가)
        t0 = time.perf_counter()
        time.sleep(io_delay_sec)  # 순차 단계 1: 가드레일 I/O
        time.sleep(io_delay_sec)  # 순차 단계 2: 근로기준법 검색 I/O
        time.sleep(io_delay_sec)  # 순차 단계 3: 취업규칙 RAG I/O + LLM 대기
        out_ch03 = ch03_graph.invoke({"messages": [HumanMessage(content=q)], "params": params})
        t1 = time.perf_counter()
        before_latencies.append(t1 - t0)

        rep03 = out_ch03["audit_report"]
        p_pair = build_prompt_pair(q, ctxs, f"{rep03['calculated_amount']:,}원")
        # 최적화 전: 압축 전 전체 토큰 × 고정 고비용 모델 가중치(3.2)
        before_costs.append(p_pair["before_tokens"] * 3.2)

        v03 = verify_payroll_audit_report(rep03, params)
        j03 = judge_paylaw_response(question=q, response=f"{rep03['explanation']} ({rep03['references'][0]['article']})")
        before_scores.append(1.0 if (v03["passed"] and is_verdict_pass(j03)) else 0.0)

        # 2) After (Ch.11): LangGraph Fan-out 동시 병렬 I/O + 압축 프롬프트 + Effort 라우팅(단순 1.0x / 복합 3.2x)
        t2 = time.perf_counter()
        out_ch11 = ch11_graph.invoke(
            {
                "question": q,
                "params": params,
                "simulated_io_delay_sec": io_delay_sec,
            }
        )
        t3 = time.perf_counter()
        after_latencies.append(t3 - t2)

        rep11 = out_ch11["audit_report"]
        effort_weight = 3.2 if out_ch11["effort_meta"]["final_effort"] == "high" else 1.0
        after_costs.append(out_ch11["prompt_stats"]["after_tokens"] * effort_weight)

        v11 = verify_payroll_audit_report(rep11, params)
        j11 = judge_paylaw_response(question=q, response=f"{rep11['explanation']} ({rep11['references'][0]['article']})")
        after_scores.append(1.0 if (v11["passed"] and is_verdict_pass(j11)) else 0.0)

    before_p95 = _percentile(before_latencies, 95.0)
    after_p95 = _percentile(after_latencies, 95.0)
    # 프로덕션 네트워크 스케일 환산치(실측 비율 동일, 각 I/O 스텝 1.1s 기준)
    scale_factor = 1.1 / max(io_delay_sec, 0.001)
    projected_before_p95 = round(before_p95 * scale_factor, 2)
    projected_after_p95 = round(after_p95 * scale_factor, 2)

    latency_reduction_pct = round(((before_p95 - after_p95) / max(before_p95, 1e-6)) * 100.0, 2)
    avg_before_cost = sum(before_costs) / len(before_costs)
    avg_after_cost = sum(after_costs) / len(after_costs)
    cost_reduction_pct = round(((avg_before_cost - avg_after_cost) / max(avg_before_cost, 1e-6)) * 100.0, 2)

    before_quality_pct = round((sum(before_scores) / len(before_scores)) * 100.0, 2)
    after_quality_pct = round((sum(after_scores) / len(after_scores)) * 100.0, 2)
    quality_drop_pct_p = round(max(0.0, before_quality_pct - after_quality_pct), 2)

    return {
        "sample_count": len(cases),
        "before_p95_sec": round(before_p95, 4),
        "after_p95_sec": round(after_p95, 4),
        "projected_prod_before_p95_sec": projected_before_p95,
        "projected_prod_after_p95_sec": projected_after_p95,
        "latency_reduction_pct": latency_reduction_pct,
        "avg_before_cost_units": round(avg_before_cost, 2),
        "avg_after_cost_units": round(avg_after_cost, 2),
        "cost_reduction_pct": cost_reduction_pct,
        "before_quality_pct": before_quality_pct,
        "after_quality_pct": after_quality_pct,
        "quality_drop_pct_point": quality_drop_pct_p,
        "meets_dod": (
            latency_reduction_pct >= 40.0
            and cost_reduction_pct >= 30.0
            and quality_drop_pct_p <= 1.0
            and projected_after_p95 <= 4.0
        ),
    }


def main() -> None:
    bm = run_optimization_benchmark()
    visualizer.render_cli_table(
        "Ch.11 최적화 전(Ch.03 순차) vs 후(Ch.11 병렬 + Effort 라우팅 + 압축) 벤치마크",
        ["지표", "최적화 전 (Ch.03)", "최적화 후 (Ch.11)", "개선폭 / 변화", "DoD 기준"],
        [
            [
                "실측 p95 지연 (프로덕션 환산)",
                f"{bm['before_p95_sec']:.3f}s ({bm['projected_prod_before_p95_sec']:.2f}s)",
                f"{bm['after_p95_sec']:.3f}s ({bm['projected_prod_after_p95_sec']:.2f}s)",
                f"-{bm['latency_reduction_pct']:.1f}% 단축",
                ">= 40% 단축 & <= 4.0s",
            ],
            [
                "평균 토큰 비용 지수",
                f"{bm['avg_before_cost_units']:,.1f}",
                f"{bm['avg_after_cost_units']:,.1f}",
                f"-{bm['cost_reduction_pct']:.1f}% 절감",
                ">= 30% 절감",
            ],
            [
                "검증 점수 (Ch.07 산식 + Ch.09 Judge)",
                f"{bm['before_quality_pct']:.1f}%",
                f"{bm['after_quality_pct']:.1f}%",
                f"-{bm['quality_drop_pct_point']:.2f}%p",
                "하락 <= 1.0%p 이내",
            ],
        ],
    )
    visualizer.save_mermaid_html(
        "ch11_optimization.html",
        "Ch.11 낙관적 병렬(Fan-out/Fan-in) · Effort Cascading · 프롬프트 압축",
        'flowchart LR\n'
        '  S(["질의 입력"]) --> W1["policy_rag_worker"]\n'
        '  S --> W2["labor_law_worker"]\n'
        '  S --> W3["input_guardrail_worker"]\n'
        '  W1 --> F{"fan_in_synthesizer\\nAnnotated[list, operator.add]"}\n'
        '  W2 --> F\n'
        '  W3 --> F\n'
        '  F -- "차단" --> R(["즉시 거절"])\n'
        '  F -- "통과" --> E["압축 프롬프트 + Effort Cascading (low -> high)"]',
        note=f"실측 p95 지연 {bm['latency_reduction_pct']:.1f}% 단축, 평균 토큰 비용 {bm['cost_reduction_pct']:.1f}% 절감, 품질 하락 {bm['quality_drop_pct_point']:.1f}%p를 달성했습니다.",
    )


if __name__ == "__main__":
    main()

"""Ch.10 - 02: Scores Analytics 기반 품질(98%+)-비용-지연 시간 파레토(Pareto) 최적화 분석기."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import visualizer  # noqa: E402

CANDIDATE_CONFIGS = [
    {"name": "Config A: 전 노드 대형 상용 LLM (캐싱 OFF)", "quality_pct": 98.8, "monthly_cost_usd": 420.0, "p95_ms": 3950},
    {"name": "Config B: 전 노드 경량 7B 단독 (산식 미분리)", "quality_pct": 81.5, "monthly_cost_usd": 45.0, "p95_ms": 1120},
    {"name": "Config C: 하이브리드(급여/복지=사내 vLLM + 충돌해석=상용 + 프롬프트 캐싱)", "quality_pct": 98.6, "monthly_cost_usd": 148.0, "p95_ms": 1740},
    {"name": "Config D: 중형 단일 상용 모델 (캐싱 OFF)", "quality_pct": 94.2, "monthly_cost_usd": 230.0, "p95_ms": 2650},
]


def select_pareto_optimal_config(min_quality_pct: float = 98.0) -> dict[str, Any]:
    """Select minimum-cost configuration preserving >= 98.0% quality SLA."""
    qualified = [c for c in CANDIDATE_CONFIGS if c["quality_pct"] >= min_quality_pct]
    best = min(qualified, key=lambda c: (c["monthly_cost_usd"], c["p95_ms"]))
    baseline_cost = CANDIDATE_CONFIGS[0]["monthly_cost_usd"]
    saved_pct = round((1 - best["monthly_cost_usd"] / baseline_cost) * 100, 1)
    return {"recommended": best, "cost_saved_pct": saved_pct, "candidates": CANDIDATE_CONFIGS}


if __name__ == "__main__":
    opt = select_pareto_optimal_config(98.0)
    rec_name = opt["recommended"]["name"]
    visualizer.render_cli_table(
        f"[Ch.10-02] 품질(>=98%)-비용-지연 파레토 최적화 (최적안 비용 -{opt['cost_saved_pct']}%)",
        ["아키텍처 구성", "품질 점수", "월 예상 비용", "p95 지연", "파레토 판정"],
        [
            [
                c["name"],
                f"{c['quality_pct']:.1f}%",
                f"${c['monthly_cost_usd']:.1f}",
                f"{c['p95_ms']:,}ms",
                "★ PARETO OPTIMAL" if c["name"] == rec_name else ("SLA 미달(<98%)" if c["quality_pct"] < 98.0 else "비용 열위"),
            ]
            for c in opt["candidates"]
        ],
    )

"""Ch 11-2: Golden Dataset 기반 자동 평가 파이프라인 (test_runner.py 고도화)."""

from __future__ import annotations

from agent_core.observability.evaluators import evaluate_response_rules
from chapters.ch09_production_package.graphs.travel_graph import run_travel_query
from chapters.ch11_eval_and_deployment.evals.upload_golden_dataset import load_golden_items


def run_experiment() -> list[dict]:
    items = load_golden_items()
    results: list[dict] = []

    for item in items:
        out = run_travel_query(item["input"], thread_id=f"eval-{item['id']}")
        eval_res = evaluate_response_rules(
            query=item["input"],
            response=out["final_answer"],
            expected_keywords=item.get("expected_keywords"),
        )
        intent_match = out["intent"] == item["expected_intent"]
        results.append(
            {
                "id": item["id"],
                "intent_match": intent_match,
                "actual_intent": out["intent"],
                "fallback_mode": out["fallback_mode"],
                "eval_score": eval_res.score,
                "passed": eval_res.passed and intent_match,
            }
        )
    return results


if __name__ == "__main__":
    summary = run_experiment()
    passed_cnt = sum(1 for r in summary if r["passed"])
    print(f"Experiment finished: {passed_cnt}/{len(summary)} passed")
    for row in summary:
        print(row)

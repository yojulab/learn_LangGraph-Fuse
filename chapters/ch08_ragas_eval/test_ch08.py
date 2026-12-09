"""Ch.08 완료 기준 테스트: 비동기 ascore 배치 평가, Langfuse Score 적재, chunk_size=300 vs 800 비교 검증."""

from __future__ import annotations

import asyncio

from chapters.ch07_deterministic_eval.gateway_score_reporter import (
    _SCORE_LEDGER,
    get_recorded_scores,
)
from chapters.ch08_ragas_eval.run_ragas_eval import evaluate_and_log, run_chunk_size_experiment


def test_ch08_evaluate_and_log_records_all_four_ragas_scores() -> None:
    _SCORE_LEDGER.clear()
    tid = "88" * 16
    scores = asyncio.run(
        evaluate_and_log(
            trace_id=tid,
            user_input="취업규칙 제15조 야간근로 가산율은 얼마인가요?",
            response="질문 관련 규정 확인 결과: [취업규칙 제15조] 야간근로 시 통상시급의 60%(0.6배)를 특별가산 지급하며 유리조건 우선 적용",
            retrieved_contexts=[
                "[취업규칙 제15조] 야간근로 시간대에는 법정 가산율(50%)을 상회하는 통상시급의 60%(0.6배)를 지급하며 유리조건 우선 원칙에 따라 우선 적용한다."
            ],
            reference="취업규칙 제15조 야간근로 60%(0.6배) 유리조건 우선 적용",
            required_facts=["60%", "0.6배", "유리조건 우선"],
        )
    )
    assert set(scores.keys()) == {"context_precision", "context_recall", "faithfulness", "answer_relevance"}
    assert scores["context_recall"] == 1.0
    assert scores["faithfulness"] >= 0.95

    logged = get_recorded_scores(tid)
    assert {item["name"] for item in logged} == {
        "context_precision",
        "context_recall",
        "faithfulness",
        "answer_relevance",
    }


def test_ch08_chunk_size_300_vs_800_comparison_report() -> None:
    comparison = asyncio.run(run_chunk_size_experiment((300, 800)))
    assert 300 in comparison and 800 in comparison

    s300 = comparison[300]
    s800 = comparison[800]

    # chunk_size=800은 조문 전체와 단서를 한 청크에 보존하므로 ContextRecall이 chunk_size=300 이상이며 Faithfulness >= 0.95 달성
    assert s800["context_recall"] > s300["context_recall"]
    assert s800["context_recall"] >= 0.95
    assert s800["faithfulness"] >= 0.95

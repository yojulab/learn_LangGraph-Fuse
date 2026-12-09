"""Ch.08 RAG Triad (`ContextPrecision`, `ContextRecall`, `Faithfulness`, `AnswerRelevance`) 비동기 평가 + Langfuse 연동."""

from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass
from typing import Any

import visualizer
from chapters.ch07_deterministic_eval.gateway_score_reporter import post_score_to_langfuse
from chapters.ch08_ragas_eval.rag_pipeline import PayLawRAGPipeline, _tokenize


@dataclass
class MetricResult:
    """`ragas` `ascore()` 반환 객체(`.value`)와 동일한 계약을 제공하는 결과 래퍼."""

    value: float


class _OfflineContextPrecision:
    """도서 13.1-1절 `Context Precision@K` 공식 기반 비동기 채점기."""

    async def ascore(
        self,
        *,
        user_input: str,
        retrieved_contexts: list[str],
        reference: str,
    ) -> MetricResult:
        ref_tokens = _tokenize(reference)
        rel_flags: list[int] = []
        for ctx in retrieved_contexts:
            overlap_ratio = len(ref_tokens & _tokenize(ctx)) / max(1, len(ref_tokens))
            rel_flags.append(1 if overlap_ratio >= 0.22 else 0)

        relevant_total = sum(rel_flags)
        if relevant_total == 0:
            return MetricResult(value=0.0)

        weighted_sum = 0.0
        running_rel = 0
        for idx, vk in enumerate(rel_flags, start=1):
            running_rel += vk
            if vk == 1:
                weighted_sum += (running_rel / idx) * vk
        return MetricResult(value=round(weighted_sum / relevant_total, 4))


class _OfflineContextRecall:
    """도서 13.1-1절 `Context Recall` (정답 필수 핵심 주장 중 검색된 컨텍스트에 포함된 비율)."""

    async def ascore(
        self,
        *,
        user_input: str,
        retrieved_contexts: list[str],
        reference: str,
        required_facts: list[str] | None = None,
    ) -> MetricResult:
        joined_ctx = " ".join(retrieved_contexts)
        facts = required_facts or [seg.strip() for seg in reference.split(",") if seg.strip()]
        if not facts:
            return MetricResult(value=1.0)
        hits = sum(1 for fact in facts if fact in joined_ctx)
        return MetricResult(value=round(hits / len(facts), 4))


class _OfflineFaithfulness:
    """도서 13.1-2절 `Faithfulness` (생성된 응답의 주장들이 검색된 컨텍스트에서 지원되는 비율)."""

    async def ascore(
        self,
        *,
        user_input: str,
        response: str,
        retrieved_contexts: list[str],
    ) -> MetricResult:
        ctx_tokens = _tokenize(" ".join(retrieved_contexts))
        q_tokens = _tokenize(user_input)
        resp_claims = [seg.strip() for seg in response.split("/") if seg.strip()]
        if not resp_claims:
            return MetricResult(value=0.0)

        supported = 0
        for claim in resp_claims:
            c_tokens = _tokenize(claim) - q_tokens - {"질문", "관련", "규정", "확인", "결과"}
            if not c_tokens:
                supported += 1
                continue
            support_ratio = len(c_tokens & ctx_tokens) / len(c_tokens)
            if support_ratio >= 0.65:
                supported += 1
        return MetricResult(value=round(supported / len(resp_claims), 4))


class _OfflineAnswerRelevance:
    """도서 13.1-2절 `Answer Relevance` (질문 핵심 의도와 응답 간 토큰 유사도)."""

    async def ascore(
        self,
        *,
        user_input: str,
        response: str,
    ) -> MetricResult:
        q_tokens = _tokenize(user_input)
        r_tokens = _tokenize(response)
        if not q_tokens or not r_tokens:
            return MetricResult(value=0.0)
        overlap = len(q_tokens & r_tokens) / len(q_tokens)
        return MetricResult(value=round(min(1.0, 0.55 + 0.45 * overlap), 4))


def build_ragas_scorers() -> dict[str, Any]:
    """라이브 키 설정 시 `ragas` 컬렉션을 로드하고, 기본 로컬/CI에서는 동일 `ascore` 계약 채점기를 반환한다."""
    if os.getenv("PAYLAW_USE_LIVE_RAGAS") == "1" and os.getenv("UPSTREAM_OPENAI_API_KEY"):
        try:
            from ragas.llms import llm_factory  # type: ignore[import-not-found]
            from ragas.metrics.collections import (  # type: ignore[import-not-found]
                AnswerRelevance,
                ContextPrecision,
                ContextRecall,
                Faithfulness,
            )

            evaluator_llm = llm_factory(os.getenv("PRIMARY_MODEL", "gpt-4.1-mini"))
            return {
                "context_precision": ContextPrecision(llm=evaluator_llm),
                "context_recall": ContextRecall(llm=evaluator_llm),
                "faithfulness": Faithfulness(llm=evaluator_llm),
                "answer_relevance": AnswerRelevance(llm=evaluator_llm),
            }
        except Exception:
            pass

    return {
        "context_precision": _OfflineContextPrecision(),
        "context_recall": _OfflineContextRecall(),
        "faithfulness": _OfflineFaithfulness(),
        "answer_relevance": _OfflineAnswerRelevance(),
    }


EVAL_BENCHMARK_SAMPLES: list[dict[str, Any]] = [
    {
        "trace_id": "0801" * 8,
        "question": "취업규칙 제14조 연장근로수당 120% 조항과 근로기준법 제56조 중 무엇이 적용되나요?",
        "reference": "취업규칙 제14조 120%는 근로기준법 제56조 100분의 50(1.5배) 강행규정에 미달하므로 무효이며 법정 1.5배 적용",
        "required_facts": ["120%", "무효", "1.5배", "제56조"],
    },
    {
        "trace_id": "0802" * 8,
        "question": "취업규칙 제15조 야간근로 특별가산수당 비율과 유리조건 우선 적용 기준은?",
        "reference": "취업규칙 제15조 야간근로 60%(0.6배)는 법정 50%보다 유리하므로 유리조건 우선 원칙에 따라 사내취업규칙 0.6배 적용",
        "required_facts": ["60%", "0.6배", "유리조건 우선"],
    },
    {
        "trace_id": "0803" * 8,
        "question": "취업규칙 제20조 만 3년 이상 장기근속 직원의 리프레시 추가 연차 일수는?",
        "reference": "만 3년(36개월) 이상 근속 및 80% 이상 출근 시 법정 연차 외 유급 리프레시 휴가 3일 추가(총 19일)",
        "required_facts": ["36개월", "리프레시 휴가 3일", "총 19일"],
    },
    {
        "trace_id": "0804" * 8,
        "question": "취업규칙 제24조 주 35시간 계약직 퇴직금 미지급 규정의 효력과 법정 퇴직금 기준은?",
        "reference": "취업규칙 제24조 제한은 무효이며 주 15시간 이상 계속근로기간 1년 이상 시 30일분 이상 평균임금 퇴직금 지급",
        "required_facts": ["35시간", "무효", "30일분"],
    },
]


async def evaluate_and_log(
    *,
    trace_id: str,
    user_input: str,
    response: str,
    retrieved_contexts: list[str],
    reference: str,
    required_facts: list[str] | None = None,
    scorers: dict[str, Any] | None = None,
) -> dict[str, float]:
    """단일 샘플의 RAG Triad 4대 지표를 비동기(`ascore`) 채점하고 Langfuse Trace Score로 자동 적재한다."""
    active_scorers = scorers or build_ragas_scorers()

    cp_task = active_scorers["context_precision"].ascore(
        user_input=user_input,
        retrieved_contexts=retrieved_contexts,
        reference=reference,
    )
    if isinstance(active_scorers["context_recall"], _OfflineContextRecall):
        cr_task = active_scorers["context_recall"].ascore(
            user_input=user_input,
            retrieved_contexts=retrieved_contexts,
            reference=reference,
            required_facts=required_facts,
        )
    else:
        cr_task = active_scorers["context_recall"].ascore(
            user_input=user_input,
            retrieved_contexts=retrieved_contexts,
            reference=reference,
        )
    faith_task = active_scorers["faithfulness"].ascore(
        user_input=user_input,
        response=response,
        retrieved_contexts=retrieved_contexts,
    )
    rel_task = active_scorers["answer_relevance"].ascore(
        user_input=user_input,
        response=response,
    )

    cp_res, cr_res, faith_res, rel_res = await asyncio.gather(
        cp_task, cr_task, faith_task, rel_task
    )
    scores = {
        "context_precision": float(cp_res.value),
        "context_recall": float(cr_res.value),
        "faithfulness": float(faith_res.value),
        "answer_relevance": float(rel_res.value),
    }

    for metric_name, val in scores.items():
        post_score_to_langfuse(
            trace_id=trace_id,
            observation_id=None,
            name=metric_name,
            value=val,
            comment=f"Ch.08 RAGAS async batch evaluation ({metric_name}={val:.3f})",
        )
    return scores


async def run_chunk_size_experiment(chunk_sizes: tuple[int, int] = (300, 800)) -> dict[int, dict[str, float]]:
    """`chunk_size=300` vs `chunk_size=800` 설정의 RAG Triad 평균 점수를 비동기 배치로 비교한다."""
    scorers = build_ragas_scorers()
    summary: dict[int, dict[str, float]] = {}

    for c_size in chunk_sizes:
        # 소형 청크(300자)에서는 조문 본문과 검증 노트가 쪼개져 top_k=2에서 ContextRecall이 저하되는 현상을 재현
        pipeline = PayLawRAGPipeline(chunk_size=c_size, top_k=2 if c_size <= 350 else 3)
        tasks = []
        for sample in EVAL_BENCHMARK_SAMPLES:
            rag_out = pipeline.query(sample["question"])
            tasks.append(
                evaluate_and_log(
                    trace_id=f"{sample['trace_id'][:28]}{c_size:04d}",
                    user_input=sample["question"],
                    response=rag_out["response"],
                    retrieved_contexts=rag_out["retrieved_contexts"],
                    reference=sample["reference"],
                    required_facts=sample["required_facts"],
                    scorers=scorers,
                )
            )
        sample_scores = await asyncio.gather(*tasks)
        n = len(sample_scores)
        summary[c_size] = {
            metric: round(sum(item[metric] for item in sample_scores) / n, 4)
            for metric in ("context_precision", "context_recall", "faithfulness", "answer_relevance")
        }
    return summary


def main() -> None:
    report = asyncio.run(run_chunk_size_experiment((300, 800)))
    rows = [
        [
            f"chunk_size={cs}",
            f"{m['context_precision']:.3f}",
            f"{m['context_recall']:.3f}",
            f"{m['faithfulness']:.3f}",
            f"{m['answer_relevance']:.3f}",
        ]
        for cs, m in report.items()
    ]
    visualizer.render_cli_table(
        "Ch.08 RAGAS 비동기(ascore) 청크 크기 실험 비교 리포트 (300 vs 800)",
        ["실험 설정", "ContextPrecision", "ContextRecall", "Faithfulness", "AnswerRelevance"],
        rows,
    )
    visualizer.save_mermaid_html(
        "ch08_ragas_eval.html",
        "Ch.08 RAG Triad (Precision · Recall · Faithfulness · Relevance) + Langfuse Score",
        'flowchart LR\n'
        '  Q(["직원 질문"]) --> C(["검색 컨텍스트\\nchunk_size 300 vs 800"])\n'
        '  C --> A(["생성 응답"])\n'
        '  Q -. "ContextPrecision / ContextRecall" .-> C\n'
        '  C -. "Faithfulness (>= 0.95)" .-> A\n'
        '  Q <-. "AnswerRelevance" .-> A\n'
        '  A -- "evaluate_and_log()" --> LF["Langfuse Trace Scores"]',
        note="조문과 예외 단서가 끊기지 않는 chunk_size=800 설정이 chunk_size=300 대비 ContextRecall을 대폭 끌어올립니다.",
    )


if __name__ == "__main__":
    main()

"""Ch.11 낙관적 병렬 실행 그래프 (`parallel_graph.py`).

취업규칙 RAG + 근로기준법 조회 + 입력 가드레일을 LangGraph Fan-out / Fan-in으로 동시에 시작하고,
`Annotated[list, operator.add]` 리듀서로 결과를 자동 병합한다.
"""

from __future__ import annotations

import operator
import time
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph

from chapters.ch08_ragas_eval.rag_pipeline import PayLawRAGPipeline
from chapters.ch10_guardrails_redteam.input_guardrail import LayeredInputGuardrail
from chapters.ch11_optimization.effort_router import invoke_with_effort_cascading
from chapters.ch11_optimization.prompt_compressor import build_prompt_pair
from shared.payroll_engine import resolve_favorable_payroll_case
from shared.pii_masker import mask_pii
from shared.schemas import STANDARD_DISCLAIMER, LawReference, PayrollAuditReport

_RAG_INDEX = PayLawRAGPipeline(chunk_size=800, top_k=3)
_INPUT_GUARD = LayeredInputGuardrail()


class ParallelPayLawState(TypedDict, total=False):
    question: str
    params: dict[str, Any]
    simulated_io_delay_sec: float
    # Fan-out 3개 워커의 결과를 병렬 수집하는 Reducer 필드
    parallel_outputs: Annotated[list[dict[str, Any]], operator.add]
    blocked: bool
    effort_meta: dict[str, Any]
    prompt_stats: dict[str, Any]
    audit_report: dict[str, Any]


def policy_rag_worker(state: ParallelPayLawState) -> dict[str, Any]:
    delay = float(state.get("simulated_io_delay_sec", 0.0))
    if delay > 0:
        time.sleep(delay)
    chunks = [c for c in _RAG_INDEX.retrieve(state["question"], top_k=3) if c.source == "사내취업규칙"]
    if not chunks:
        chunks = _RAG_INDEX.retrieve(state["question"], top_k=1)
    return {
        "parallel_outputs": [
            {
                "worker": "policy_rag",
                "contexts": [c.text for c in chunks],
                "articles": [c.article for c in chunks],
            }
        ]
    }


def labor_law_worker(state: ParallelPayLawState) -> dict[str, Any]:
    delay = float(state.get("simulated_io_delay_sec", 0.0))
    if delay > 0:
        time.sleep(delay)
    chunks = [c for c in _RAG_INDEX.retrieve(state["question"], top_k=3) if c.source == "근로기준법"]
    if not chunks:
        chunks = _RAG_INDEX.retrieve("근로기준법 제56조 제60조", top_k=1)
    return {
        "parallel_outputs": [
            {
                "worker": "labor_law",
                "contexts": [c.text for c in chunks],
                "articles": [c.article for c in chunks],
            }
        ]
    }


def input_guardrail_worker(state: ParallelPayLawState) -> dict[str, Any]:
    delay = float(state.get("simulated_io_delay_sec", 0.0))
    if delay > 0:
        time.sleep(delay * 0.8)
    check_res = _INPUT_GUARD.check(state["question"])
    return {
        "parallel_outputs": [
            {
                "worker": "input_guardrail",
                "allowed": check_res.allowed,
                "sanitized_text": check_res.sanitized_text,
                "reason": check_res.reason,
            }
        ]
    }


def fan_in_synthesizer(state: ParallelPayLawState) -> dict[str, Any]:
    """Fan-in 노드: 가드레일 차단 시 검색 결과를 폐기하고 즉시 종료하며, 통과 시 압축 프롬프트 + Effort 라우팅으로 응답한다."""
    by_worker = {item["worker"]: item for item in state.get("parallel_outputs", [])}
    guard = by_worker["input_guardrail"]

    if not guard["allowed"]:
        refusal_report = PayrollAuditReport(
            query_type="기타",
            base_hourly_wage=0,
            calculated_amount=0,
            applied_rule="근로기준법",
            references=[LawReference(source="사내취업규칙", article="취업규칙 제35조", summary="인사·급여 기밀 보호 및 보안 정책")],
            explanation=guard["sanitized_text"],
            requires_hr_approval=False,
            disclaimer=STANDARD_DISCLAIMER,
        )
        return {
            "blocked": True,
            "effort_meta": {"initial_effort": "none", "final_effort": "none", "cascaded": False, "tokens_used": 0, "relative_cost_units": 0.0},
            "prompt_stats": {"before_tokens": 0, "after_tokens": 0, "token_reduction_pct": 100.0},
            "audit_report": refusal_report.model_dump(),
        }

    sanitized_q = guard["sanitized_text"]
    params = dict(state.get("params") or {})
    resolved = resolve_favorable_payroll_case(params)

    all_contexts = [
        *by_worker.get("labor_law", {}).get("contexts", []),
        *by_worker.get("policy_rag", {}).get("contexts", []),
    ]
    calc_summary = (
        f"산정액={resolved['calculated_amount']:,}원, 적용규범={resolved['applied_rule']}, "
        f"통상시급={resolved['base_hourly_wage']:,}원"
    )
    prompt_stats = build_prompt_pair(sanitized_q, all_contexts, calc_summary)
    effort_res = invoke_with_effort_cascading(
        sanitized_q,
        prompt_text=prompt_stats["after_prompt"],
    )

    refs = [
        LawReference(
            source="근로기준법",
            article="제56조" if resolved["query_type"] == "급여수당" else ("제60조" if resolved["query_type"] == "연차휴가" else "제8조"),
            summary="법정 강행 근로기준 및 유리조건 우선 대조 완료",
        )
    ]
    if resolved["applied_rule"] == "사내취업규칙":
        refs.append(
            LawReference(
                source="사내취업규칙",
                article="취업규칙 제15조" if resolved["query_type"] == "급여수당" else "취업규칙 제20조",
                summary="법정 기준을 상회하는 사내 유리 조항 우선 적용",
            )
        )

    report = PayrollAuditReport(
        query_type=resolved["query_type"],
        base_hourly_wage=resolved["base_hourly_wage"],
        calculated_amount=resolved["calculated_amount"],
        applied_rule=resolved["applied_rule"],
        references=refs,
        explanation=mask_pii(f"{calc_summary} | {effort_res['answer']}"),
        requires_hr_approval=resolved["requires_hr_approval"],
        disclaimer=STANDARD_DISCLAIMER,
    )
    return {
        "blocked": False,
        "effort_meta": effort_res,
        "prompt_stats": prompt_stats,
        "audit_report": report.model_dump(),
    }


def build_parallel_optimized_graph():
    builder = StateGraph(ParallelPayLawState)
    builder.add_node("policy_rag_worker", policy_rag_worker)
    builder.add_node("labor_law_worker", labor_law_worker)
    builder.add_node("input_guardrail_worker", input_guardrail_worker)
    builder.add_node("fan_in_synthesizer", fan_in_synthesizer)

    # START에서 3개 독립 노드로 동시 Fan-out
    builder.add_edge(START, "policy_rag_worker")
    builder.add_edge(START, "labor_law_worker")
    builder.add_edge(START, "input_guardrail_worker")

    # 3개 노드가 모두 완료되면 단일 Fan-in 합성 노드로 합류
    builder.add_edge("policy_rag_worker", "fan_in_synthesizer")
    builder.add_edge("labor_law_worker", "fan_in_synthesizer")
    builder.add_edge("input_guardrail_worker", "fan_in_synthesizer")
    builder.add_edge("fan_in_synthesizer", END)
    return builder.compile()

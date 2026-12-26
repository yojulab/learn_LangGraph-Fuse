"""Ch.01 LangChain Core: 모델 추상화, RunnableLambda 산식 분리, Structured Output & 트리밍 메모리."""

from __future__ import annotations

import json
from typing import Any

from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, trim_messages
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables import Runnable, RunnableLambda
from langchain_core.runnables.history import RunnableWithMessageHistory

import visualizer
from shared.llm_factory import create_chat_model
from shared.payroll_engine import HITL_APPROVAL_THRESHOLD_KRW, calc_overtime_pay
from shared.pii_masker import mask_pii
from shared.schemas import STANDARD_DISCLAIMER, LawReference, PayrollAuditReport

_SESSION_STORE: dict[str, InMemoryChatMessageHistory] = {}


def build_model_factory(
    provider: str = "openai",
    model: str | None = None,
    *,
    temperature: float = 0.0,
    base_url: str | None = None,
    force_live: bool = False,
) -> BaseChatModel:
    """1. `init_chat_model` 기반 OpenAI / Anthropic / vLLM 전환 모델 팩토리."""
    return create_chat_model(
        provider=provider,
        model=model,
        temperature=temperature,
        base_url=base_url,
        force_live=force_live,
    )


def _estimate_tokens(messages: list[BaseMessage]) -> int:
    """외부 토크나이저 의존 없이 한·영 혼합 메시지 토큰 길이를 보수적으로 추정한다."""
    total_chars = sum(len(str(m.content)) for m in messages)
    return max(1, int(total_chars * 0.6) + 4 * len(messages))


def _prepare_payroll_payload(raw_input: dict[str, Any]) -> dict[str, Any]:
    """입력 PII를 마스킹하고 결정론적 산식 엔진(`calc_overtime_pay`)으로 수당을 계산한다."""
    hourly_wage = int(raw_input["hourly_wage"])
    overtime_hours = float(raw_input.get("overtime_hours", 0.0))
    night_hours = float(raw_input.get("night_hours", 0.0))
    holiday_hours = float(raw_input.get("holiday_hours", 0.0))
    note = mask_pii(str(raw_input.get("question", "연장·야간·휴일 수당 정산 요청")))

    use_favorable_night = bool(raw_input.get("apply_company_favorable", False))
    night_rate = 0.6 if (use_favorable_night and night_hours > 0) else 0.5
    calc = calc_overtime_pay(
        hourly_wage,
        overtime_hours,
        night_hours,
        holiday_hours,
        night_addon_rate=night_rate,
    )
    applied_rule = "사내취업규칙" if (use_favorable_night and night_hours > 0) else "근로기준법"

    refs = [
        LawReference(
            source="근로기준법",
            article="제56조",
            summary="연장 1.5배, 야간 0.5배 가산, 휴일 8시간 이내 1.5배·8시간 초과 2.0배 가산 지급",
        ).model_dump()
    ]
    if applied_rule == "사내취업규칙":
        refs.append(
            LawReference(
                source="사내취업규칙",
                article="취업규칙 제15조",
                summary="야간근로 시 법정(50%)을 상회하는 통상시급 60%(0.6배) 특별가산 지급",
            ).model_dump()
        )

    total_amount = calc["total_allowance"]
    explanation = (
        f"[{note}] 통상시급 {hourly_wage:,}원 기준 연장 {overtime_hours}h({calc['overtime_pay']:,}원), "
        f"야간 {night_hours}h({calc['night_pay']:,}원), 휴일 {holiday_hours}h({calc['holiday_pay']:,}원)로 "
        f"총 {total_amount:,}원이 산정되었습니다."
    )
    return {
        "query_type": "급여수당",
        "base_hourly_wage": hourly_wage,
        "calculated_amount": total_amount,
        "applied_rule": applied_rule,
        "references": refs,
        "explanation": explanation,
        "requires_hr_approval": total_amount >= HITL_APPROVAL_THRESHOLD_KRW,
        "disclaimer": STANDARD_DISCLAIMER,
        "raw_calc": calc,
    }


def _to_structured_prompt(computed: dict[str, Any]) -> list[BaseMessage]:
    return [
        SystemMessage(
            content=(
                "당신은 PayLaw-Guard 급여 감사 해설 에이전트입니다. "
                "제공된 산식 엔진 JSON의 금액(calculated_amount)을 절대 임의 수정하지 말고 "
                "PayrollAuditReport 스키마에 맞춰 구조화 리포트를 반환하세요."
            )
        ),
        HumanMessage(content=json.dumps(computed, ensure_ascii=False)),
    ]


def build_payroll_audit_chain(provider: str = "openai") -> Runnable[dict[str, Any], PayrollAuditReport]:
    """2. `RunnableLambda(calc_overtime_pay)` + `with_structured_output(PayrollAuditReport, method="json_schema")` 파이프 체인."""
    chat_model = build_model_factory(provider=provider)
    structured_llm = chat_model.with_structured_output(PayrollAuditReport, method="json_schema")
    return (
        RunnableLambda(_prepare_payroll_payload)
        | RunnableLambda(_to_structured_prompt)
        | structured_llm
    )


def get_session_history(session_id: str) -> InMemoryChatMessageHistory:
    if session_id not in _SESSION_STORE:
        _SESSION_STORE[session_id] = InMemoryChatMessageHistory()
    return _SESSION_STORE[session_id]


def build_conversational_payroll_chain(
    provider: str = "openai",
    max_tokens: int = 1500,
) -> RunnableWithMessageHistory:
    """3. `RunnableWithMessageHistory` + `trim_messages(max_tokens=1500)` 대화형 체인."""
    chat_model = build_model_factory(provider=provider)
    trimmer = trim_messages(
        max_tokens=max_tokens,
        strategy="last",
        token_counter=_estimate_tokens,
        include_system=True,
        allow_partial=False,
        start_on="human",
    )
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "당신은 (주)AXFoundly 급여·근로기준법 상담 도우미입니다. 모든 PII는 마스킹된 상태로만 응답하세요.",
            ),
            MessagesPlaceholder(variable_name="history"),
            ("human", "{question}"),
        ]
    )

    def _sanitize_and_trim(inputs: dict[str, Any]) -> dict[str, Any]:
        clean_q = mask_pii(str(inputs["question"]))
        history_msgs = list(inputs.get("history", []))
        trimmed_history = trimmer.invoke(history_msgs) if history_msgs else []
        return {"question": clean_q, "history": trimmed_history}

    base_chain = RunnableLambda(_sanitize_and_trim) | prompt | chat_model
    return RunnableWithMessageHistory(
        base_chain,
        get_session_history,
        input_messages_key="question",
        history_messages_key="history",
    )


def main() -> None:
    chain = build_payroll_audit_chain()
    demo_cases = [
        {"hourly_wage": 20000, "overtime_hours": 10, "night_hours": 4, "holiday_hours": 0, "question": "김민준(010-1234-5678) 10월 수당 검산"},
        {"hourly_wage": 15000, "overtime_hours": 6, "night_hours": 0, "holiday_hours": 10, "question": "이서연 휴일 10시간 초과근로 검산"},
        {"hourly_wage": 25000, "overtime_hours": 28, "night_hours": 0, "holiday_hours": 0, "question": "고액 소급 수당 정산(100만 원 초과)"},
    ]
    reports = chain.batch(demo_cases)
    rows = [
        [
            f"{r.base_hourly_wage:,}원",
            f"{r.calculated_amount:,}원",
            r.applied_rule,
            ", ".join(ref.article for ref in r.references),
            "필요(HITL)" if r.requires_hr_approval else "자동승인",
        ]
        for r in reports
    ]
    visualizer.render_cli_table(
        "Ch.01 RunnableLambda + Structured Output 급여 수당 검산 리포트",
        ["통상시급", "산정 수당(1원 단위)", "적용 규범", "근거 조문", "HR 승인"],
        rows,
    )
    visualizer.save_mermaid_html(
        "ch01_langchain_core.html",
        "Ch.01 LangChain 코어: 산식 엔진 분리 & json_schema 구조화 출력",
        'flowchart LR\n'
        '  A["입력 + PII 마스킹"] --> B["RunnableLambda\\ncalc_overtime_pay()"]\n'
        '  B --> C["init_chat_model\\nOpenAI / Anthropic / vLLM"]\n'
        '  C --> D["with_structured_output\\nPayrollAuditReport (json_schema)"]',
        note="계산은 순수 Python 산식 엔진이 1원 단위로 수행하고, LLM은 법령 근거와 해설만 구조화 JSON으로 반환합니다.",
    )


if __name__ == "__main__":
    main()

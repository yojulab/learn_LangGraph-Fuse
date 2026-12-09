"""Ch.01 완료 기준 테스트: 10건 급여 입력 스키마·금액 100% 일치 및 트리밍 메모리 검증."""

from __future__ import annotations

import pytest

from chapters.ch01_langchain_core.chain_payroll import (
    _SESSION_STORE,
    _estimate_tokens,
    build_conversational_payroll_chain,
    build_model_factory,
    build_payroll_audit_chain,
)
from shared.payroll_engine import calc_overtime_pay
from shared.schemas import PayrollAuditReport

TEN_PAYROLL_CASES = [
    {"hourly_wage": 10320, "overtime_hours": 5.0, "night_hours": 0.0, "holiday_hours": 0.0},
    {"hourly_wage": 12000, "overtime_hours": 8.0, "night_hours": 2.0, "holiday_hours": 0.0},
    {"hourly_wage": 15000, "overtime_hours": 4.0, "night_hours": 4.0, "holiday_hours": 8.0},
    {"hourly_wage": 18000, "overtime_hours": 10.0, "night_hours": 3.0, "holiday_hours": 10.0},
    {"hourly_wage": 20000, "overtime_hours": 12.0, "night_hours": 6.0, "holiday_hours": 0.0},
    {"hourly_wage": 22000, "overtime_hours": 0.0, "night_hours": 0.0, "holiday_hours": 12.0},
    {"hourly_wage": 25000, "overtime_hours": 15.0, "night_hours": 5.0, "holiday_hours": 4.0},
    {"hourly_wage": 30000, "overtime_hours": 24.0, "night_hours": 0.0, "holiday_hours": 0.0},
    {"hourly_wage": 16500, "overtime_hours": 2.5, "night_hours": 1.5, "holiday_hours": 6.0},
    {"hourly_wage": 35000, "overtime_hours": 20.0, "night_hours": 4.0, "holiday_hours": 8.0},
]


@pytest.mark.parametrize("case", TEN_PAYROLL_CASES)
def test_ch01_ten_payroll_cases_schema_and_exact_amount(case: dict) -> None:
    chain = build_payroll_audit_chain(provider="openai")
    report = chain.invoke(
        {
            **case,
            "question": "내 연락처는 010-9999-8888이고 주민번호는 900101-1234567입니다. 수당 계산해 주세요.",
        }
    )

    assert isinstance(report, PayrollAuditReport)
    expected = calc_overtime_pay(
        case["hourly_wage"],
        case["overtime_hours"],
        case["night_hours"],
        case["holiday_hours"],
    )
    assert report.base_hourly_wage == case["hourly_wage"]
    assert report.calculated_amount == expected["total_allowance"]
    assert len(report.references) >= 1
    assert "010-9999-8888" not in report.explanation
    assert "900101-1234567" not in report.explanation
    assert "참고" in report.disclaimer or "유권해석" in report.disclaimer


def test_ch01_model_factory_provider_abstraction() -> None:
    for provider in ("openai", "anthropic", "vllm", "offline"):
        llm = build_model_factory(provider=provider)
        res = llm.invoke("2026년 최저임금 알려줘")
        assert res.content


def test_ch01_message_history_and_trim_messages_1500_tokens() -> None:
    _SESSION_STORE.clear()
    conv = build_conversational_payroll_chain(max_tokens=1500)
    cfg = {"configurable": {"session_id": "emp-session-01"}}

    for turn in range(12):
        long_q = f"[턴 {turn}] " + ("연장근로 제56조 및 취업규칙 문의드립니다. " * 25)
        ans = conv.invoke({"question": long_q}, config=cfg)
        assert ans.content

    history = _SESSION_STORE["emp-session-01"]
    assert len(history.messages) == 24
    # 트리밍 적용 시 1500 토큰 이하로 안전하게 절단되는지 확인
    from langchain_core.messages import trim_messages

    trimmed = trim_messages(
        history.messages,
        max_tokens=1500,
        strategy="last",
        token_counter=_estimate_tokens,
        start_on="human",
    )
    assert _estimate_tokens(trimmed) <= 1500
    assert len(trimmed) < len(history.messages)

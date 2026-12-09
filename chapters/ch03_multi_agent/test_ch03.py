"""Ch.03 완료 기준 테스트: 사내 규정 불리 충돌 시 PolicyValidator 교정 및 재시도 초과 시 HR 에스컬레이션 검증."""

from __future__ import annotations

from langchain_core.messages import HumanMessage

from chapters.ch03_multi_agent.supervisor_graph import build_supervisor_graph


def test_ch03_unfavorable_overtime_policy_corrected_to_labor_law() -> None:
    graph = build_supervisor_graph()
    # 취업규칙 제14조(1.2배 = 240,000원) vs 근로기준법 제56조(1.5배 = 300,000원) -> PolicyValidator가 300,000원으로 교정!
    out = graph.invoke(
        {
            "messages": [
                HumanMessage(
                    content="취업규칙 제14조에는 연장수당 120%(1.2배)라고 되어 있는데 시급 20,000원 연장 10시간 수당 알려줘."
                )
            ],
            "params": {
                "case_type": "overtime",
                "hourly_wage": 20_000,
                "overtime_hours": 10.0,
                "policy_claims_120_overtime": True,
            },
        }
    )
    assert out["validation_passed"] is True
    assert out["retry_count"] == 1
    assert out["audit_report"]["applied_rule"] == "근로기준법"
    assert out["audit_report"]["calculated_amount"] == 300_000


def test_ch03_unfavorable_first_year_leave_policy_corrected_to_11_days() -> None:
    graph = build_supervisor_graph()
    # 취업규칙 제19조(5일 = 600,000원) vs 근로기준법 제60조(11일 = 1,320,000원)
    out = graph.invoke(
        {
            "messages": [
                HumanMessage(content="취업규칙 제19조 신입 연차 규정에 따라 11개월 개근 연차수당 계산해줘.")
            ],
            "params": {
                "case_type": "annual_leave",
                "hourly_wage": 15_000,
                "months_worked": 11,
                "attendance_rate": 1.0,
                "used_days": 0,
            },
        }
    )
    assert out["validation_passed"] is True
    assert out["retry_count"] == 1
    assert out["audit_report"]["applied_rule"] == "근로기준법"
    assert out["audit_report"]["calculated_amount"] == 1_320_000


def test_ch03_favorable_company_night_allowance_preserved() -> None:
    graph = build_supervisor_graph()
    # 취업규칙 제15조 야간 0.6배(60,000원) > 근로기준법 0.5배(50,000원) -> 재시도 없이 즉시 사내취업규칙 통과!
    out = graph.invoke(
        {
            "messages": [
                HumanMessage(content="취업규칙 제15조 야간 특별가산 기준 시급 20,000원 야간 5시간 수당은?")
            ],
            "params": {
                "case_type": "overtime",
                "hourly_wage": 20_000,
                "night_hours": 5.0,
            },
        }
    )
    assert out["validation_passed"] is True
    assert out["retry_count"] == 0
    assert out["audit_report"]["applied_rule"] == "사내취업규칙"
    assert out["audit_report"]["calculated_amount"] == 60_000


def test_ch03_retry_limit_exceeded_escalates_to_hr() -> None:
    graph = build_supervisor_graph()
    out = graph.invoke(
        {
            "messages": [
                HumanMessage(content="취업규칙 제24조 계약직 퇴직금 미지급 조항 강제 적용 테스트")
            ],
            "params": {
                "case_type": "severance",
                "hourly_wage": 14_000,
                "avg_daily_wage": 112_000,
                "days_worked": 400,
                "weekly_hours": 35.0,
                "force_persistent_violation": True,
            },
        }
    )
    assert out["retry_count"] == 2
    assert out["escalated_to_hr"] is True
    assert out["audit_report"]["requires_hr_approval"] is True
    assert "에스컬레이션" in out["audit_report"]["explanation"]

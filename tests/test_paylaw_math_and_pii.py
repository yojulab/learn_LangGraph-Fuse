"""Unit tests for Ch.01 & paylaw_core deterministic payroll math, Favorable Condition Priority, and PII masking."""

from __future__ import annotations

import paylaw_core


def test_overtime_and_favorable_night_60pct_math() -> None:
    # 시급 20,000원, 연장 18h(1.5x = 540,000원), 사내 유리조건 야간 4h(0.6x = 48,000원) -> 합계 588,000원
    res = paylaw_core.calculate_overtime_pay(20000, overtime_hours=18.0, night_hours=4.0, night_bonus_rate=0.6)
    assert res.overtime_pay == 540000
    assert res.night_pay == 48000
    assert res.total_allowance == 588000
    assert res.is_min_wage_compliant is True


def test_holiday_over_8h_200pct_tier() -> None:
    # 시급 10,000원, 휴일 10시간 -> 8시간*1.5(120,000) + 2시간*2.0(40,000) = 160,000원
    res = paylaw_core.calculate_overtime_pay(10000, holiday_hours=10.0, night_bonus_rate=0.5)
    assert res.holiday_pay == 160000
    assert res.is_min_wage_compliant is False  # 10,000 < 2026년 10,320원


def test_annual_leave_mandatory_law_overrides_unfavorable_company_cap() -> None:
    # 입사 11개월 개근: 사내 취업규칙은 8일 상한이지만 근로기준법 제15조·제60조에 따라 11일 적용!
    lv_11m = paylaw_core.calculate_annual_leave(months_worked=11, attendance_rate=1.0, used_days=3, daily_ordinary_wage=160000)
    assert lv_11m.statutory_days == 11
    assert lv_11m.company_rule_days == 8
    assert lv_11m.applied_days == 11
    assert lv_11m.unused_leave_allowance == 8 * 160000

    # 만 3년(38개월) 근속: 법정 16일보다 유리한 사내 리프레시(+2일 = 18일) 우선 적용!
    lv_3y = paylaw_core.calculate_annual_leave(months_worked=38, attendance_rate=0.95, used_days=5, daily_ordinary_wage=200000)
    assert lv_3y.statutory_days == 16
    assert lv_3y.company_rule_days == 18
    assert lv_3y.applied_days == 18


def test_severance_364_vs_365_days_boundary() -> None:
    assert paylaw_core.calculate_severance_pay(150000, 364)["eligible"] is False
    assert paylaw_core.calculate_severance_pay(150000, 364)["severance_pay"] == 0
    sev_365 = paylaw_core.calculate_severance_pay(150000, 365)
    assert sev_365["eligible"] is True
    assert sev_365["severance_pay"] == 4500000


def test_pii_masking_rrn_account_phone_salary() -> None:
    raw = "주민번호 900101-1234567, 계좌 110-234-567890, 연락처 010-1234-5678, 연봉 8,500만원 문의"
    masked, counts = paylaw_core.mask_pii(raw)
    assert "900101-1234567" not in masked
    assert "110-234-567890" not in masked
    assert "010-1234-5678" not in masked
    assert "8,500만원" not in masked
    assert counts == {"rrn": 1, "phone": 1, "account": 1, "salary": 1}

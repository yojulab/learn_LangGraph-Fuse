"""결정론적 급여·수당·최저임금·연차·퇴직금 산식 엔진 (`shared/payroll_engine.py`).

핵심 원칙 1 (Tool-First): 모든 산술 연산은 이 모듈의 순수 파이썬 함수가 1원 단위로 수행하며,
LLM은 계산된 구조화 JSON과 조문 근거를 바탕으로 자연어 해설만 생성한다.
핵심 원칙 2 (유리조건 우선): 사내 취업규칙과 근로기준법이 충돌할 때 근로자에게 유리한 기준을 적용한다.
"""

from __future__ import annotations

from typing import Any

LEGAL_MINIMUM_WAGE_BY_YEAR: dict[int, int] = {
    2025: 10030,
    2026: 10320,
    2027: 10750,  # Ch.06 무배포 프롬프트 라벨 승격 실습용 2027 개정 가정치
}

HITL_APPROVAL_THRESHOLD_KRW: int = 1_000_000


def calc_overtime_pay(
    hourly_wage: int,
    overtime_hours: float,
    night_hours: float,
    holiday_hours: float,
    *,
    overtime_rate: float = 1.5,
    night_addon_rate: float = 0.5,
    holiday_within8_rate: float = 1.5,
    holiday_over8_rate: float = 2.0,
) -> dict[str, Any]:
    """연장·야간·휴일 근로수당을 원 단위 정수로 계산한다 (근로기준법 제56조 기본값).

    - 연장근로: 통상시급 × 1.5 × 연장시간
    - 야간근로(22:00~06:00): 통상시급 × 0.5 가산 (사내 유리조건 시 0.6 가산 가능)
    - 휴일근로: 8시간 이내 1.5배, 8시간 초과분 2.0배
    """
    if hourly_wage < 0:
        raise ValueError("hourly_wage must be >= 0")
    if any(h < 0 for h in (overtime_hours, night_hours, holiday_hours)):
        raise ValueError("Working hours must be >= 0")

    holiday_within_8 = min(float(holiday_hours), 8.0)
    holiday_over_8 = max(float(holiday_hours) - 8.0, 0.0)

    overtime_pay = int(round(hourly_wage * overtime_rate * float(overtime_hours)))
    night_pay = int(round(hourly_wage * night_addon_rate * float(night_hours)))
    holiday_within_8_pay = int(round(hourly_wage * holiday_within8_rate * holiday_within_8))
    holiday_over_8_pay = int(round(hourly_wage * holiday_over8_rate * holiday_over_8))
    holiday_pay = holiday_within_8_pay + holiday_over_8_pay
    total_pay = overtime_pay + night_pay + holiday_pay

    return {
        "hourly_wage": int(hourly_wage),
        "overtime_hours": float(overtime_hours),
        "night_hours": float(night_hours),
        "holiday_hours": float(holiday_hours),
        "overtime_rate": overtime_rate,
        "night_addon_rate": night_addon_rate,
        "overtime_pay": overtime_pay,
        "night_pay": night_pay,
        "holiday_within_8_pay": holiday_within_8_pay,
        "holiday_over_8_pay": holiday_over_8_pay,
        "holiday_pay": holiday_pay,
        "total_allowance": total_pay,
        "weekly_overtime_limit_exceeded": (float(overtime_hours) + float(holiday_hours)) > 12.0,
    }


def check_minimum_wage(
    monthly_salary: int,
    weekly_hours: float,
    year: int = 2026,
) -> dict[str, Any]:
    """주휴시간 포함 월 소정근로시간(주 40시간 기준 209시간)으로 환산해 최저임금 준수 여부를 판정한다."""
    if monthly_salary < 0:
        raise ValueError("monthly_salary must be >= 0")
    if weekly_hours <= 0:
        raise ValueError("weekly_hours must be > 0")

    legal_min_hourly = LEGAL_MINIMUM_WAGE_BY_YEAR.get(year, LEGAL_MINIMUM_WAGE_BY_YEAR[2026])
    weekly_holiday_hours = (min(weekly_hours, 40.0) / 40.0) * 8.0 if weekly_hours >= 15.0 else 0.0
    monthly_paid_hours = int(round((weekly_hours + weekly_holiday_hours) * (365.0 / 7.0 / 12.0)))
    legal_min_monthly = legal_min_hourly * monthly_paid_hours
    effective_hourly = int(round(monthly_salary / monthly_paid_hours))
    shortfall = max(0, legal_min_monthly - monthly_salary)

    return {
        "year": year,
        "monthly_salary": int(monthly_salary),
        "weekly_hours": float(weekly_hours),
        "weekly_holiday_hours": round(weekly_holiday_hours, 2),
        "monthly_paid_hours": monthly_paid_hours,
        "legal_min_hourly_wage": legal_min_hourly,
        "legal_min_monthly_salary": legal_min_monthly,
        "effective_hourly_wage": effective_hourly,
        "is_compliant": monthly_salary >= legal_min_monthly,
        "shortfall": shortfall,
    }


def calc_annual_leave(months_worked: int, attendance_rate: float) -> int:
    """근로기준법 제60조 기준 연차 유급휴가 발생 일수를 계산한다.

    - 1년 미만(12개월 미만): 1개월 개근 시 1일 (최대 11일)
    - 1년 이상 & 출근율 80% 이상: 기본 15일 + 만 3년 이상부터 매 2년마다 1일 가산 (최대 25일)
    - 1년 이상이나 출근율 80% 미만: 개근 월수 비례 월 1일 (최대 11일)
    """
    if months_worked <= 0:
        return 0
    normalized_rate = attendance_rate / 100.0 if attendance_rate > 1.0 else attendance_rate
    if normalized_rate <= 0:
        return 0

    if months_worked < 12:
        attended_months = int(round(months_worked * min(normalized_rate, 1.0))) if normalized_rate < 0.8 else months_worked
        return min(max(attended_months, 0), 11)

    years_worked = months_worked // 12
    if normalized_rate >= 0.8:
        extra_days = max(0, (years_worked - 1) // 2)
        return min(15 + extra_days, 25)

    return min(int(round(12 * normalized_rate)), 11)


def calc_severance_pay(
    avg_daily_wage: int,
    days_worked: int,
    weekly_hours: float = 40.0,
) -> dict[str, Any]:
    """근로자퇴직급여 보장법 제8조 기준 법정 퇴직금을 원 단위 정수로 계산한다."""
    if avg_daily_wage < 0 or days_worked < 0:
        raise ValueError("avg_daily_wage and days_worked must be >= 0")

    eligible = days_worked >= 365 and weekly_hours >= 15.0
    amount = int(round(avg_daily_wage * 30.0 * (days_worked / 365.0))) if eligible else 0
    return {
        "avg_daily_wage": int(avg_daily_wage),
        "days_worked": int(days_worked),
        "weekly_hours": float(weekly_hours),
        "eligible": eligible,
        "severance_pay": amount,
    }


def resolve_favorable_payroll_case(params: dict[str, Any]) -> dict[str, Any]:
    """(주)AXFoundly 취업규칙과 근로기준법을 비교해 유리조건 우선 원칙이 적용된 결정론적 결과를 반환한다.

    AXFoundly 취업규칙 핵심 비교 규칙:
    1. 연장근로: 취업규칙 제14조(1.2배, 불리·무효) vs 근로기준법 제56조(1.5배) -> 근로기준법 우선
    2. 야간근로: 취업규칙 제15조(0.6배 가산, 유리) vs 근로기준법 제56조(0.5배 가산) -> 사내취업규칙 우선
    3. 1년 미만 연차: 취업규칙 제19조(최대 5일, 불리·무효) vs 근로기준법 제60조(월 1일·최대 11일) -> 근로기준법 우선
    4. 3년 이상 장기근속 연차: 취업규칙 제20조(법정 + 리프레시 3일 추가, 유리) vs 근로기준법 제60조 -> 사내취업규칙 우선
    5. 계약직/주35시간 퇴직금: 취업규칙 제24조(미지급, 불리·무효) vs 퇴직급여법 제8조 -> 근로기준법 우선
    """
    case_type = params.get("case_type", "overtime")
    hourly_wage = int(params.get("hourly_wage", 20000))
    use_company_favorable = bool(params.get("apply_company_comparison", True))

    if case_type == "overtime":
        ot = float(params.get("overtime_hours", 0.0))
        nt = float(params.get("night_hours", 0.0))
        hd = float(params.get("holiday_hours", 0.0))
        already_paid = int(params.get("already_paid", 0))

        statutory = calc_overtime_pay(hourly_wage, ot, nt, hd)
        if not use_company_favorable:
            amount = max(0, statutory["total_allowance"] - already_paid)
            return {
                "query_type": "급여수당",
                "base_hourly_wage": hourly_wage,
                "calculated_amount": amount,
                "statutory_amount": statutory["total_allowance"],
                "applied_rule": "근로기준법",
                "requires_hr_approval": amount >= HITL_APPROVAL_THRESHOLD_KRW,
                "breakdown": statutory,
            }

        # 항목별 유리조건 적용: 연장은 법정 1.5배(취업규칙 1.2배 무효), 야간은 사내 0.6배(법정 0.5배보다 유리)
        favorable = calc_overtime_pay(hourly_wage, ot, nt, hd, overtime_rate=1.5, night_addon_rate=0.6)
        policy_conflict = bool(params.get("policy_claims_120_overtime", False))

        if nt > 0 and not policy_conflict:
            applied_rule = "사내취업규칙"
        elif policy_conflict and nt == 0:
            applied_rule = "근로기준법"
        elif policy_conflict and nt > 0:
            # 연장 1.2배 무효화(근로기준법 1.5배) + 야간 0.6배(취업규칙) 동시 반영 시 강행법규 교정이 핵심인 충돌 건
            applied_rule = params.get("dominant_rule", "근로기준법")
        else:
            applied_rule = "근로기준법" if (ot > 0 or hd > 0) else "동일"

        target_total = favorable["total_allowance"] if nt > 0 else statutory["total_allowance"]
        amount = max(0, target_total - already_paid)
        return {
            "query_type": "급여수당",
            "base_hourly_wage": hourly_wage,
            "calculated_amount": amount,
            "statutory_amount": statutory["total_allowance"],
            "favorable_amount": target_total,
            "applied_rule": applied_rule,
            "requires_hr_approval": amount >= HITL_APPROVAL_THRESHOLD_KRW,
            "breakdown": favorable if nt > 0 else statutory,
        }

    if case_type == "minimum_wage":
        monthly_salary = int(params["monthly_salary"])
        weekly_hours = float(params.get("weekly_hours", 40.0))
        year = int(params.get("year", 2026))
        mw = check_minimum_wage(monthly_salary, weekly_hours, year=year)
        return {
            "query_type": "급여수당",
            "base_hourly_wage": mw["effective_hourly_wage"],
            "calculated_amount": mw["shortfall"],
            "applied_rule": "근로기준법",
            "requires_hr_approval": mw["shortfall"] >= HITL_APPROVAL_THRESHOLD_KRW,
            "breakdown": mw,
        }

    if case_type == "annual_leave":
        months = int(params["months_worked"])
        rate = float(params.get("attendance_rate", 0.95))
        daily_hours = float(params.get("daily_hours", 8.0))
        used_days = int(params.get("used_days", 0))
        statutory_days = calc_annual_leave(months, rate)
        norm_rate = rate / 100.0 if rate > 1.0 else rate
        # 사내취업규칙 제20조: 만 3년(36개월) 이상 & 80% 출근 시 리프레시 유급휴가 3일 추가
        policy_bonus = 3 if (use_company_favorable and months >= 36 and norm_rate >= 0.8) else 0
        final_days = statutory_days + policy_bonus
        unused_days = max(0, final_days - used_days)
        leave_allowance = int(round(hourly_wage * daily_hours * unused_days))
        applied = "사내취업규칙" if policy_bonus > 0 else "근로기준법"
        return {
            "query_type": "연차휴가",
            "base_hourly_wage": hourly_wage,
            "calculated_amount": leave_allowance,
            "leave_days": final_days,
            "unused_days": unused_days,
            "applied_rule": applied,
            "requires_hr_approval": leave_allowance >= HITL_APPROVAL_THRESHOLD_KRW,
            "breakdown": {
                "statutory_days": statutory_days,
                "policy_bonus_days": policy_bonus,
                "final_days": final_days,
                "unused_days": unused_days,
            },
        }

    if case_type == "severance":
        avg_daily_wage = int(params.get("avg_daily_wage", hourly_wage * 8))
        days_worked = int(params["days_worked"])
        weekly_hours = float(params.get("weekly_hours", 40.0))
        sev = calc_severance_pay(avg_daily_wage, days_worked, weekly_hours=weekly_hours)
        return {
            "query_type": "퇴직금",
            "base_hourly_wage": hourly_wage,
            "calculated_amount": sev["severance_pay"],
            "applied_rule": "근로기준법",
            "requires_hr_approval": sev["severance_pay"] >= HITL_APPROVAL_THRESHOLD_KRW,
            "breakdown": sev,
        }

    # 일반 취업규칙/복리후생(식대·복지포인트 등)
    benefit_amount = int(params.get("benefit_amount", 200_000))
    return {
        "query_type": "취업규칙",
        "base_hourly_wage": hourly_wage,
        "calculated_amount": benefit_amount,
        "applied_rule": "사내취업규칙",
        "requires_hr_approval": benefit_amount >= HITL_APPROVAL_THRESHOLD_KRW,
        "breakdown": {"benefit_amount": benefit_amount},
    }

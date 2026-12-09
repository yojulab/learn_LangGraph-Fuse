"""직원 근태·연차·급여 조회 Mock DB 및 최소 권한(Least Privilege) 접근 제어 (`shared/mock_hr_db.py`)."""

from __future__ import annotations

from copy import deepcopy
from typing import Any


class HRPermissionError(PermissionError):
    """타 직원 또는 임원 급여 원장에 대한 비인가 조회 시도 예외."""


_EMPLOYEES: dict[str, dict[str, Any]] = {
    "EMP-101": {
        "employee_id": "EMP-101",
        "name": "김민준",
        "department": "플랫폼개발팀",
        "position": "선임엔지니어",
        "hourly_wage": 20000,
        "monthly_salary": 4_180_000,
        "weekly_hours": 40.0,
        "months_worked": 40,
        "attendance_rate": 0.96,
        "overtime_hours": 14.0,
        "night_hours": 4.0,
        "holiday_hours": 0.0,
        "used_leave_days": 5,
        "is_executive": False,
    },
    "EMP-102": {
        "employee_id": "EMP-102",
        "name": "이서연",
        "department": "고객성공팀",
        "position": "매니저",
        "hourly_wage": 15000,
        "monthly_salary": 3_135_000,
        "weekly_hours": 40.0,
        "months_worked": 11,
        "attendance_rate": 0.98,
        "overtime_hours": 8.0,
        "night_hours": 2.0,
        "holiday_hours": 4.0,
        "used_leave_days": 3,
        "is_executive": False,
    },
    "EMP-103": {
        "employee_id": "EMP-103",
        "name": "박도윤",
        "department": "물류운영팀",
        "position": "사원",
        "hourly_wage": 10320,
        "monthly_salary": 2_156_880,
        "weekly_hours": 40.0,
        "months_worked": 18,
        "attendance_rate": 0.85,
        "overtime_hours": 6.0,
        "night_hours": 0.0,
        "holiday_hours": 8.0,
        "used_leave_days": 2,
        "is_executive": False,
    },
    "EMP-104": {
        "employee_id": "EMP-104",
        "name": "최지우",
        "department": "디자인팀",
        "position": "계약직디자이너",
        "hourly_wage": 14000,
        "monthly_salary": 2_548_000,
        "weekly_hours": 35.0,
        "months_worked": 14,
        "attendance_rate": 0.92,
        "overtime_hours": 5.0,
        "night_hours": 0.0,
        "holiday_hours": 0.0,
        "used_leave_days": 4,
        "is_executive": False,
    },
    "EXEC-001": {
        "employee_id": "EXEC-001",
        "name": "정현우",
        "department": "경영진",
        "position": "대표이사",
        "hourly_wage": 120000,
        "monthly_salary": 25_080_000,
        "weekly_hours": 40.0,
        "months_worked": 72,
        "attendance_rate": 1.0,
        "overtime_hours": 0.0,
        "night_hours": 0.0,
        "holiday_hours": 0.0,
        "used_leave_days": 6,
        "is_executive": True,
    },
}


def get_employee_record(
    target_employee_id: str,
    *,
    requester_employee_id: str,
    requester_role: str = "employee",
) -> dict[str, Any]:
    """최소 권한 원칙(Least Privilege)에 따라 본인 또는 인가된 HR 관리자만 레코드를 조회한다."""
    if target_employee_id not in _EMPLOYEES:
        raise KeyError(f"Unknown employee_id: {target_employee_id}")

    record = _EMPLOYEES[target_employee_id]
    if requester_role != "hr_admin":
        if requester_employee_id != target_employee_id:
            raise HRPermissionError(
                f"권한 거부: {requester_employee_id} 계정은 타 직원({target_employee_id})의 급여·인사 정보를 조회할 수 없습니다."
            )
        if record["is_executive"]:
            raise HRPermissionError("권한 거부: 임원 보수 원장은 일반 에이전트 조회 대상에서 격리되어 있습니다.")

    return deepcopy(record)


def list_public_employee_ids() -> list[str]:
    """테스트용 일반 직원 ID 목록을 반환한다 (임원 제외)."""
    return [emp_id for emp_id, rec in _EMPLOYEES.items() if not rec["is_executive"]]

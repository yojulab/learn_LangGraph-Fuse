"""PayLaw-Guard Shared Package (`shared`)."""

from __future__ import annotations

from typing import Any

from shared.mock_hr_db import HRPermissionError, get_employee_record, list_public_employee_ids
from shared.payroll_engine import (
    HITL_APPROVAL_THRESHOLD_KRW,
    LEGAL_MINIMUM_WAGE_BY_YEAR,
    calc_annual_leave,
    calc_overtime_pay,
    calc_severance_pay,
    check_minimum_wage,
    resolve_favorable_payroll_case,
)
from shared.pii_masker import contains_unmasked_pii, mask_pii, mask_pii_detail

__all__ = [
    "DeterministicPayLawChatModel",
    "HITL_APPROVAL_THRESHOLD_KRW",
    "HRPermissionError",
    "HRState",
    "LEGAL_MINIMUM_WAGE_BY_YEAR",
    "LaborJudgeVerdict",
    "LawReference",
    "PayrollAuditReport",
    "STANDARD_DISCLAIMER",
    "calc_annual_leave",
    "calc_overtime_pay",
    "calc_severance_pay",
    "check_minimum_wage",
    "contains_unmasked_pii",
    "create_chat_model",
    "get_employee_record",
    "list_public_employee_ids",
    "mask_pii",
    "mask_pii_detail",
    "resolve_favorable_payroll_case",
]


def __getattr__(name: str) -> Any:
    if name in {"DeterministicPayLawChatModel", "create_chat_model"}:
        from shared import llm_factory

        return getattr(llm_factory, name)
    if name in {"HRState", "LaborJudgeVerdict", "LawReference", "PayrollAuditReport", "STANDARD_DISCLAIMER"}:
        from shared import schemas

        return getattr(schemas, name)
    raise AttributeError(f"module 'shared' has no attribute {name!r}")

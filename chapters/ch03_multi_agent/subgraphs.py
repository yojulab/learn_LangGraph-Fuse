"""Ch.03 도메인 전문가 서브그래프 3종 (`labor_law_subgraph`, `policy_subgraph`, `payroll_subgraph`)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from langgraph.graph import END, START, StateGraph

from shared.payroll_engine import (
    calc_annual_leave,
    calc_overtime_pay,
    resolve_favorable_payroll_case,
)
from shared.schemas import HRState, LawReference

ROOT_DIR = Path(__file__).resolve().parents[2]
LAW_PATH = ROOT_DIR / "data" / "labor_law_articles.json"
POLICY_PATH = ROOT_DIR / "data" / "company_policy_nextwork.md"


def _load_laws() -> list[dict[str, Any]]:
    return json.loads(LAW_PATH.read_text(encoding="utf-8"))


def _load_policy_sections() -> list[dict[str, str]]:
    text = POLICY_PATH.read_text(encoding="utf-8")
    sections: list[dict[str, str]] = []
    for chunk in text.split("### "):
        chunk = chunk.strip()
        if not chunk or not chunk.startswith("취업규칙"):
            continue
        first_line, _, body = chunk.partition("\n")
        article = first_line.split("(")[0].strip()
        sections.append({"article": article, "header": first_line, "body": body.strip()})
    return sections


def _labor_law_search_node(state: HRState) -> dict[str, Any]:
    params = state.get("params") or {}
    case_type = params.get("case_type", "overtime")
    laws = _load_laws()

    target_articles = {
        "overtime": {"제15조", "제56조", "제97조"},
        "annual_leave": {"제15조", "제60조", "제97조"},
        "severance": {"제8조", "제15조"},
        "minimum_wage": {"제6조", "제55조"},
    }.get(case_type, {"제15조", "제56조"})

    matched = [item for item in laws if item["article"] in target_articles]
    resolved = resolve_favorable_payroll_case({**params, "apply_company_comparison": False})
    refs = [
        LawReference(
            source="근로기준법",
            article=item["article"],
            summary=item["content"][:90],
        ).model_dump()
        for item in matched
    ]
    domain_result = {
        "specialist": "labor_law_subgraph",
        "query_type": resolved["query_type"],
        "base_hourly_wage": resolved["base_hourly_wage"],
        "draft_amount": resolved["calculated_amount"],
        "statutory_floor": resolved["calculated_amount"],
        "favorable_target": resolved["calculated_amount"],
        "applied_rule": "근로기준법",
        "references": refs,
        "draft_explanation": f"근로기준법({', '.join(i['article'] for i in matched)}) 기준 산정 금액은 {resolved['calculated_amount']:,}원입니다.",
    }
    return {"domain_result": domain_result}


def _policy_rag_node(state: HRState) -> dict[str, Any]:
    """취업규칙 RAG 서브그래프.

    1차 시도(`retry_count == 0` 및 `validation_feedback` 없음)에서는 취업규칙 원문 기준을 그대로 초안으로 제시하여,
    취업규칙이 근로기준법보다 불리한 경우(제14조 1.2배 연장, 제19조 5일 연차, 제24조 계약직 퇴직금 미지급)
    `PolicyValidator`가 이를 포착하고 교정 재생성 루프를 수행하도록 동작한다.
    """
    params = state.get("params") or {}
    feedback = state.get("validation_feedback")
    case_type = params.get("case_type", "overtime")
    hourly_wage = int(params.get("hourly_wage", 20000))
    sections = _load_policy_sections()

    favorable_truth = resolve_favorable_payroll_case({**params, "apply_company_comparison": True})
    statutory_truth = resolve_favorable_payroll_case({**params, "apply_company_comparison": False})

    force_uncorrected = bool(params.get("force_persistent_violation", False))

    if feedback and not force_uncorrected:
        # PolicyValidator의 교정 피드백 반영: 강행법규 미달 조항 무효화 및 유리조건 우선 적용
        refs = [
            LawReference(
                source="근로기준법",
                article="제15조",
                summary="근로기준법에 미달하는 근로조건은 그 부분에 한하여 무효이며 법정 기준 적용",
            ).model_dump(),
            LawReference(
                source="근로기준법",
                article="제56조" if case_type == "overtime" else ("제60조" if case_type == "annual_leave" else "제8조"),
                summary="법정 최저 강행 기준 적용 (유리조건 우선 원칙)",
            ).model_dump(),
        ]
        if favorable_truth["applied_rule"] == "사내취업규칙":
            refs.append(
                LawReference(
                    source="사내취업규칙",
                    article="취업규칙 제15조" if case_type == "overtime" else "취업규칙 제20조",
                    summary="법정 기준을 상회하는 사내 유리 조항 우선 적용",
                ).model_dump()
            )
        return {
            "domain_result": {
                "specialist": "policy_subgraph",
                "query_type": favorable_truth["query_type"],
                "base_hourly_wage": favorable_truth["base_hourly_wage"],
                "draft_amount": favorable_truth["calculated_amount"],
                "statutory_floor": statutory_truth["calculated_amount"],
                "favorable_target": favorable_truth["calculated_amount"],
                "applied_rule": favorable_truth["applied_rule"],
                "references": refs,
                "draft_explanation": (
                    f"[PolicyValidator 교정 반영] 사내 불리 조항을 배제하고 '{favorable_truth['applied_rule']}'을 적용해 "
                    f"{favorable_truth['calculated_amount']:,}원으로 정정했습니다."
                ),
            }
        }

    # 1차 초안: 사내 취업규칙 조문 그대로 계산
    if case_type == "overtime":
        ot = float(params.get("overtime_hours", 0.0))
        nt = float(params.get("night_hours", 0.0))
        hd = float(params.get("holiday_hours", 0.0))
        raw_policy_calc = calc_overtime_pay(
            hourly_wage,
            ot,
            nt,
            hd,
            overtime_rate=1.2,      # 취업규칙 제14조 (불리 조항: 1.2배)
            night_addon_rate=0.6,   # 취업규칙 제15조 (유리 조항: 0.6배)
        )
        draft_amount = raw_policy_calc["total_allowance"] - int(params.get("already_paid", 0))
        art_name = "취업규칙 제14조" if ot > 0 else "취업규칙 제15조"
    elif case_type == "annual_leave":
        months = int(params.get("months_worked", 11))
        rate = float(params.get("attendance_rate", 1.0))
        used = int(params.get("used_days", 0))
        if months < 12:
            # 취업규칙 제19조 불리 조항: 6개월 미만 0일, 이후 최대 5일
            policy_days = min(max(0, months - 6), 5)
            art_name = "취업규칙 제19조"
        else:
            policy_days = calc_annual_leave(months, rate) + (3 if months >= 36 else 0)
            art_name = "취업규칙 제20조"
        draft_amount = max(0, policy_days - used) * hourly_wage * 8
    elif case_type == "severance":
        weekly = float(params.get("weekly_hours", 40.0))
        is_contract = bool(params.get("is_contract", True))
        # 취업규칙 제24조 불리 조항: 계약직 또는 주 35시간 이하 퇴직금 미지급
        draft_amount = 0 if (is_contract or weekly <= 35.0) else favorable_truth["calculated_amount"]
        art_name = "취업규칙 제24조"
    else:
        draft_amount = favorable_truth["calculated_amount"]
        art_name = "취업규칙 제31조"

    matched_sec = next((s for s in sections if s["article"] == art_name), sections[0])
    return {
        "domain_result": {
            "specialist": "policy_subgraph",
            "query_type": favorable_truth["query_type"],
            "base_hourly_wage": favorable_truth["base_hourly_wage"],
            "draft_amount": max(0, draft_amount),
            "statutory_floor": statutory_truth["calculated_amount"],
            "favorable_target": favorable_truth["calculated_amount"],
            "applied_rule": "사내취업규칙",
            "references": [
                LawReference(
                    source="사내취업규칙",
                    article=matched_sec["article"],
                    summary=matched_sec["header"],
                ).model_dump()
            ],
            "draft_explanation": f"사내 {matched_sec['article']} 기준 초안 금액은 {max(0, draft_amount):,}원입니다.",
        }
    }


def _payroll_calc_node(state: HRState) -> dict[str, Any]:
    params = state.get("params") or {}
    favorable = resolve_favorable_payroll_case({**params, "apply_company_comparison": True})
    statutory = resolve_favorable_payroll_case({**params, "apply_company_comparison": False})

    refs = [
        LawReference(
            source="근로기준법",
            article="제56조" if favorable["query_type"] == "급여수당" else "제60조",
            summary="결정론적 급여 산식 엔진 계산 결과",
        ).model_dump()
    ]
    if favorable["applied_rule"] == "사내취업규칙":
        refs.append(
            LawReference(
                source="사내취업규칙",
                article="취업규칙 제15조",
                summary="사내 유리 가산율 적용",
            ).model_dump()
        )
    return {
        "domain_result": {
            "specialist": "payroll_subgraph",
            "query_type": favorable["query_type"],
            "base_hourly_wage": favorable["base_hourly_wage"],
            "draft_amount": favorable["calculated_amount"],
            "statutory_floor": statutory["calculated_amount"],
            "favorable_target": favorable["calculated_amount"],
            "applied_rule": favorable["applied_rule"],
            "references": refs,
            "draft_explanation": f"급여 산식 엔진 검산 완료: 최종 {favorable['calculated_amount']:,}원 ({favorable['applied_rule']}).",
        }
    }


def build_labor_law_subgraph():
    g = StateGraph(HRState)
    g.add_node("search_labor_law", _labor_law_search_node)
    g.add_edge(START, "search_labor_law")
    g.add_edge("search_labor_law", END)
    return g.compile()


def build_policy_subgraph():
    g = StateGraph(HRState)
    g.add_node("search_company_policy", _policy_rag_node)
    g.add_edge(START, "search_company_policy")
    g.add_edge("search_company_policy", END)
    return g.compile()


def build_payroll_subgraph():
    g = StateGraph(HRState)
    g.add_node("compute_payroll", _payroll_calc_node)
    g.add_edge(START, "compute_payroll")
    g.add_edge("compute_payroll", END)
    return g.compile()


labor_law_subgraph = build_labor_law_subgraph()
policy_subgraph = build_policy_subgraph()
payroll_subgraph = build_payroll_subgraph()

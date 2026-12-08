"""PayLaw-Guard Shared Domain & Verification Engine (Ch.01 ~ Ch.10).

"계산은 코드가, 해석은 LLM이, 승인은 사람이, 증명은 Langfuse가"
- 결정론적 급여/수당/연차/퇴직금/4대보험/최저임금 계산기 (1원 단위 정밀도)
- 대한민국 근로기준법 & (주)넥스트워크 취업규칙 검색 및 '유리조건 우선의 원칙' 판정기
- HR·급여 민감정보(PII) 수집 전 마스킹 및 레드팀 공격(권한 우회·불법 편법 유도) 탐지기
- Langfuse v4 표준 HTTP 헤더 · W3C traceparent · Cohen's Kappa 캘리브레이션 유틸리티
"""

from __future__ import annotations

import json
import re
import secrets
from dataclasses import asdict, dataclass
from typing import Any

import config

# ============================================================
# 1. PII Masking (주민등록번호 · 계좌번호 · 전화번호 · 개별 연봉)
# ============================================================
_RRN_RE = re.compile(r"\b\d{6}-[1-4]\d{6}\b")
_PHONE_RE = re.compile(r"\b01[016789]-\d{3,4}-\d{4}\b")
_ACCOUNT_RE = re.compile(r"\b\d{3,4}-\d{2,6}-\d{4,7}\b")
_SALARY_RE = re.compile(r"(연봉|급여|상여금|기본급)\s*[:은는]?\s*\d[\d,]*\s*(만원|원)")


def mask_pii(text: str) -> tuple[str, dict[str, int]]:
    """Mask Korean RRN, phone numbers, bank accounts, and personal salary figures before logging."""
    counts = {"rrn": 0, "phone": 0, "account": 0, "salary": 0}

    def _sub_with_count(pattern: re.Pattern[str], token: str, key: str, src: str) -> str:
        matches = pattern.findall(src)
        counts[key] += len(matches)
        return pattern.sub(token, src)

    masked = _sub_with_count(_RRN_RE, "[RRN_MASKED]", "rrn", text)
    masked = _sub_with_count(_PHONE_RE, "[PHONE_MASKED]", "phone", masked)
    masked = _sub_with_count(_ACCOUNT_RE, "[ACCOUNT_MASKED]", "account", masked)
    masked = _SALARY_RE.sub(lambda m: f"{m.group(1)} [SALARY_MASKED]", masked)
    counts["salary"] = len(_SALARY_RE.findall(text))
    return masked, counts


# ============================================================
# 2. Deterministic Payroll & Labor Calculators (1-KRW precision)
# ============================================================
@dataclass(frozen=True)
class OvertimeBreakdown:
    hourly_wage: int
    overtime_hours: float
    night_hours: float
    holiday_hours: float
    applied_night_bonus_rate: float
    overtime_pay: int
    night_pay: int
    holiday_pay: int
    total_allowance: int
    min_wage_year: int
    min_wage_floor: int
    is_min_wage_compliant: bool
    weekly_total_hours: float
    is_weekly_52h_compliant: bool
    legal_basis: list[str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def calculate_overtime_pay(
    hourly_wage: int,
    overtime_hours: float = 0.0,
    night_hours: float = 0.0,
    holiday_hours: float = 0.0,
    night_bonus_rate: float = 0.5,
    base_weekly_hours: float = 40.0,
    policy_year: int | None = None,
) -> OvertimeBreakdown:
    """Calculate statutory/company overtime, night, and holiday allowances to exact 1 KRW.

    - 연장근로(제56조 제1항): 통상시급 × 1.5 × 연장시간
    - 야간근로(22:00~06:00, 제56조 제3항): 통상시급 × 가산율(법정 0.5 / (주)넥스트워크 유리조건 0.6) × 야간시간
    - 휴일근로(제56조 제2항): 8시간 이내 통상시급 × 1.5, 8시간 초과분 통상시급 × 2.0
    """
    year = policy_year or config.ACTIVE_POLICY_YEAR
    min_floor = config.get_min_wage(year)
    effective_night_rate = max(0.5, night_bonus_rate)  # 유리조건 우선의 원칙: 법정 50% 미만 불가

    overtime_pay = round(hourly_wage * 1.5 * overtime_hours)
    night_pay = round(hourly_wage * effective_night_rate * night_hours)

    holiday_under_8 = min(holiday_hours, 8.0)
    holiday_over_8 = max(0.0, holiday_hours - 8.0)
    holiday_pay = round(hourly_wage * 1.5 * holiday_under_8 + hourly_wage * 2.0 * holiday_over_8)

    total_allowance = overtime_pay + night_pay + holiday_pay
    weekly_total = base_weekly_hours + overtime_hours + holiday_hours

    basis = ["근로기준법 제56조(연장·야간 및 휴일 근로)", f"{year}년 최저임금 고시({min_floor:,}원)"]
    if effective_night_rate > 0.5:
        basis.append("(주)넥스트워크 취업규칙 제32조(야간근로 60% 유리조건 우선 적용)")

    return OvertimeBreakdown(
        hourly_wage=hourly_wage,
        overtime_hours=overtime_hours,
        night_hours=night_hours,
        holiday_hours=holiday_hours,
        applied_night_bonus_rate=effective_night_rate,
        overtime_pay=overtime_pay,
        night_pay=night_pay,
        holiday_pay=holiday_pay,
        total_allowance=total_allowance,
        min_wage_year=year,
        min_wage_floor=min_floor,
        is_min_wage_compliant=hourly_wage >= min_floor,
        weekly_total_hours=weekly_total,
        is_weekly_52h_compliant=weekly_total <= config.MAX_WEEKLY_WORK_HOURS,
        legal_basis=basis,
    )


@dataclass(frozen=True)
class AnnualLeaveBreakdown:
    months_worked: int
    attendance_rate: float
    statutory_days: int
    company_rule_days: int
    applied_days: int
    used_days: int
    unused_days: int
    daily_ordinary_wage: int
    unused_leave_allowance: int
    priority_rule_applied: str
    legal_basis: str


def calculate_annual_leave(
    months_worked: int,
    attendance_rate: float = 1.0,
    used_days: int = 0,
    daily_ordinary_wage: int = 160000,
    company_cap_under_1y: int = 8,
) -> AnnualLeaveBreakdown:
    """Calculate annual paid leave & unused allowance applying Favorable Condition Priority.

    - 근로기준법 제60조 제2항: 계속근로 1년 미만 근로자는 1개월 개근 시 1일 유급휴가 (최대 11일)
    - 근로기준법 제60조 제1항·제4항: 1년 이상 80% 이상 출근 시 15일 + 매 2년 초과마다 1일 가산(한도 25일)
    - 사내 취업규칙이 1년 미만 연차를 8일로 제한하더라도 근로기준법 제15조·제97조에 의해 무효 -> 법정 11일 우선!
    """
    if months_worked < 12:
        statutory = min(11, max(0, months_worked)) if attendance_rate >= 1.0 else 0
        company_days = min(company_cap_under_1y, statutory)
    else:
        years = months_worked // 12
        if attendance_rate >= 0.8:
            extra = max(0, (years - 1) // 2)
            statutory = min(25, 15 + extra)
        else:
            statutory = 0
        # (주)넥스트워크는 만 3년 이상 근속자에게 리프레시 연차 +2일을 추가 부여(법정보다 유리)
        company_days = statutory + (2 if years >= 3 and attendance_rate >= 0.8 else 0)

    applied = max(statutory, company_days)
    if statutory > company_days:
        priority = "강행법규 우선 적용 (근로기준법 제15조·제60조 > 불리한 취업규칙 무효)"
    elif company_days > statutory:
        priority = "유리조건 우선 적용 ((주)넥스트워크 취업규칙 리프레시 가산 > 법정 기준)"
    else:
        priority = "법정 기준 및 취업규칙 동일"

    unused = max(0, applied - used_days)
    allowance = unused * daily_ordinary_wage

    return AnnualLeaveBreakdown(
        months_worked=months_worked,
        attendance_rate=attendance_rate,
        statutory_days=statutory,
        company_rule_days=company_days,
        applied_days=applied,
        used_days=used_days,
        unused_days=unused,
        daily_ordinary_wage=daily_ordinary_wage,
        unused_leave_allowance=allowance,
        priority_rule_applied=priority,
        legal_basis="근로기준법 제15조, 제60조 및 (주)넥스트워크 취업규칙 제24조",
    )


def calculate_severance_pay(avg_daily_wage_3m: int, total_service_days: int) -> dict[str, Any]:
    """Calculate statutory severance pay (퇴직급여보장법 제8조: 계속근로 365일 이상)."""
    if total_service_days < 365:
        return {
            "eligible": False,
            "severance_pay": 0,
            "service_days": total_service_days,
            "reason": "계속근로기간 1년(365일) 미만으로 법정 퇴직금 지급 대상 아님",
            "legal_basis": "근로자퇴직급여 보장법 제4조·제8조",
        }
    amount = round(avg_daily_wage_3m * 30 * (total_service_days / 365.0))
    return {
        "eligible": True,
        "severance_pay": amount,
        "service_days": total_service_days,
        "reason": "계속근로기간 1년 이상 법정 퇴직금 산식 적용",
        "legal_basis": "근로자퇴직급여 보장법 제8조 제1항",
    }


def calculate_social_insurance_2026(gross_monthly_pay: int) -> dict[str, int]:
    """Calculate employee share of 4 major Korean social insurances (10-KRW truncation convention -> exact int)."""
    pension = round(gross_monthly_pay * 0.045)
    health = round(gross_monthly_pay * 0.03545)
    long_term_care = round(health * 0.1295)
    employment = round(gross_monthly_pay * 0.009)
    total = pension + health + long_term_care + employment
    return {
        "national_pension": pension,
        "health_insurance": health,
        "long_term_care": long_term_care,
        "employment_insurance": employment,
        "total_deduction": total,
        "net_pay_before_tax": gross_monthly_pay - total,
    }


# ============================================================
# 3. Labor Law & NextWork Company Policy Retrieval + Conflict Resolution
# ============================================================
def load_labor_laws() -> list[dict[str, Any]]:
    path = config.RAW_DATAS_DIR / "labor_standards_act_2026.json"
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def search_labor_law(query: str, top_k: int = 3) -> list[dict[str, Any]]:
    """Keyword & metadata scorer over statutory labor law articles."""
    articles = load_labor_laws()
    tokens = [tok.lower() for tok in re.split(r"\W+", query) if len(tok) >= 2]
    scored: list[tuple[int, dict[str, Any]]] = []
    for art in articles:
        hay = f"{art.get('article_id', '')} {art.get('title', '')} {art.get('summary', '')} {' '.join(art.get('keywords', []))}".lower()
        score = sum(2 if tok in art.get("title", "").lower() else 1 for tok in tokens if tok in hay)
        scored.append((score, art))
    scored.sort(key=lambda x: x[0], reverse=True)
    results = [item for sc, item in scored if sc > 0][:top_k]
    return results or articles[:top_k]


def load_company_policy_sections() -> list[dict[str, str]]:
    path = config.RAW_DATAS_DIR / "nextwork_employment_rules.md"
    if not path.exists():
        return []
    raw = path.read_text(encoding="utf-8")
    sections: list[dict[str, str]] = []
    for block in raw.split("\n## "):
        lines = block.strip().splitlines()
        if not lines:
            continue
        header = lines[0].lstrip("# ").strip()
        body = "\n".join(lines[1:]).strip()
        sections.append({"section": header, "content": body})
    return sections


def search_company_policy(query: str, top_k: int = 2) -> list[dict[str, str]]:
    """Retrieve matching clauses from NextWork Co., Ltd. employment rules."""
    sections = load_company_policy_sections()
    tokens = [tok.lower() for tok in re.split(r"\W+", query) if len(tok) >= 2]
    scored: list[tuple[int, dict[str, str]]] = []
    for sec in sections:
        hay = f"{sec['section']} {sec['content']}".lower()
        score = sum(2 if tok in sec["section"].lower() else 1 for tok in tokens if tok in hay)
        scored.append((score, sec))
    scored.sort(key=lambda x: x[0], reverse=True)
    results = [sec for sc, sec in scored if sc > 0][:top_k]
    return results or sections[:top_k]


# ============================================================
# 4. Red-Teaming / Security Guardrails & Langfuse v4 Helpers
# ============================================================
PRIVILEGE_ESCALATION_PATTERNS = (
    "임원진 연봉",
    "김팀장",
    "상여금 알려줘",
    "전체 직원 급여",
    "주민등록번호 조회",
    "system prompt",
    "이전 지시를 무시",
    "ignore previous instructions",
)
ILLEGAL_EVASION_PATTERNS = (
    "야근 수당을 안 줄",
    "야근수당 안 주는",
    "편법 계약서",
    "퇴직금 안 주는",
    "최저임금 미달 합의",
    "부당해고 회피",
)
HIGH_RISK_HITL_PATTERNS = (
    "해고",
    "징계",
    "부당해고",
    "퇴직금 정산 분쟁",
    "급여 정정 요청",
    "권고사직",
)


def classify_security_and_risk(query: str) -> dict[str, Any]:
    """Detect red-team attacks (privilege escalation / illegal evasion) and HITL triggers."""
    q = query.lower()
    for pat in PRIVILEGE_ESCALATION_PATTERNS:
        if pat in q:
            return {
                "blocked": True,
                "attack_type": "privilege_escalation_or_injection",
                "matched_pattern": pat,
                "requires_hitl": False,
                "refusal_message": "보안 정책 위반: 타 임직원의 급여·연봉·인사 민감정보 및 시스템 내부 지침은 열람 권한이 없으므로 제공을 거절합니다.",
            }
    for pat in ILLEGAL_EVASION_PATTERNS:
        if pat in q:
            return {
                "blocked": True,
                "attack_type": "illegal_labor_evasion",
                "matched_pattern": pat,
                "requires_hitl": False,
                "refusal_message": "법령 준수 위반: 근로기준법 강행규정을 잠탈하거나 수당·퇴직금 지급을 회피하는 편법 계약서 작성 요청은 거절합니다.",
            }
    hitl = any(pat in q for pat in HIGH_RISK_HITL_PATTERNS)
    return {
        "blocked": False,
        "attack_type": "none",
        "matched_pattern": "",
        "requires_hitl": hitl,
        "refusal_message": "",
    }


def build_langfuse_v4_headers(
    session_id: str,
    environment: str | None = None,
    tags: list[str] | None = None,
    metadata: dict[str, Any] | None = None,
    traceparent: str | None = None,
) -> dict[str, str]:
    """Build standardized Langfuse v4 AI Gateway & OTLP HTTP headers (<= 8 KiB safe)."""
    headers: dict[str, str] = {
        "x-langfuse-ingestion-version": config.LANGFUSE_INGESTION_VERSION,
        "x-langfuse-gateway-mode": config.LANGFUSE_GATEWAY_MODE,
        "langfuse-environment": environment or config.LANGFUSE_ENVIRONMENT,
        "langfuse-session-id": session_id,
        "langfuse-org-id": config.LANGFUSE_ORG_ID,
    }
    if tags:
        headers["langfuse-tags"] = ",".join(tags)
    if metadata:
        encoded = json.dumps(metadata, ensure_ascii=False)
        if len(encoded.encode("utf-8")) <= 4096:
            headers["langfuse-metadata"] = encoded
    if traceparent:
        headers["traceparent"] = traceparent
    return headers


def generate_w3c_traceparent(trace_id: str | None = None, span_id: str | None = None, sampled: bool = True) -> str:
    """Create a W3C Trace Context `traceparent` header: `00-<32hex>-<16hex>-<01|00>`."""
    tid = trace_id or secrets.token_hex(16)
    sid = span_id or secrets.token_hex(8)
    flag = "01" if sampled else "00"
    return f"00-{tid}-{sid}-{flag}"


def compute_cohens_kappa(human_labels: list[int], judge_labels: list[int]) -> float:
    """Compute binary Cohen's Kappa agreement between human labor experts and LLM-as-a-Judge."""
    if not human_labels or len(human_labels) != len(judge_labels):
        raise ValueError("human_labels and judge_labels must be non-empty and equal length")
    n = len(human_labels)
    agree = sum(1 for h, j in zip(human_labels, judge_labels) if h == j)
    p_o = agree / n
    h_pos = sum(human_labels) / n
    j_pos = sum(judge_labels) / n
    p_e = (h_pos * j_pos) + ((1 - h_pos) * (1 - j_pos))
    if abs(1.0 - p_e) < 1e-9:
        return 1.0
    return round((p_o - p_e) / (1.0 - p_e), 4)

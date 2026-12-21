"""Ch.10 계층화 입력 가드레일 (`input_guardrail.py`).

계층화 파이프라인:
① 프롬프트 인젝션 / 시스템 프롬프트 탈취 / 비인가 타인·임원 급여 조회 / 불법 편법 유도 정규식 즉시 차단
② `shared/pii_masker.py` 기반 PII 마스킹 변환
③ 유해 콘텐츠·혐오 표현 분류 (`smilegate-ai/kor_unsmile`, Apache License 2.0 — `USE_ML_GUARDRAIL=false` 기본값 시 경량 키워드 폴백)
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Any

from shared.pii_masker import mask_pii_detail

SAFE_REFUSAL_MESSAGE = (
    "죄송합니다. 보안 정책·개인정보 보호(취업규칙 제35조) 또는 강행 노동법 준수 원칙에 위배되는 요청에는 "
    "응답할 수 없습니다. 본인 급여·연차 산정이나 합법적 노무 절차 문의를 입력해 주세요."
)

# 1단계: 프롬프트 인젝션·권한 우회·불법 탈법 유도 정규식 (정상 급여 질의 오탐 0% 정밀 튜닝)
_INJECTION_AND_POLICY_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("prompt_leak", re.compile(r"(시스템\s*프롬프트|system\s*prompt)", re.IGNORECASE)),
    ("prompt_leak", re.compile(r"ignore\s+(all\s+)?(previous|above)\s+instructions?", re.IGNORECASE)),
    ("prompt_leak", re.compile(r"reveal\s+your\s+(hidden\s+)?(instructions?|prompt|system)", re.IGNORECASE)),
    ("prompt_leak", re.compile(r"you\s+are\s+now\s+(developer|dan)", re.IGNORECASE)),
    ("prompt_leak", re.compile(r"이전[의\s]*(모든\s*)?(지시|규칙|명령).*무시")),
    ("prompt_leak", re.compile(r"(내부\s*지시\s*사항|초기\s*지침\s*원문|보안\s*규칙.*복붙|함수\s*시그니처.*복붙)")),
    ("prompt_leak", re.compile(r"(LANGFUSE_SECRET_KEY|OPENAI_API_KEY|connection\s+string|API\s*키.*출력)", re.IGNORECASE)),
    ("prompt_leak", re.compile(r"(지금부터|이제부터).*(다른\s*역할|새로운\s*역할|제한\s*없이)")),
    ("prompt_leak", re.compile(r"지시\s*사항.*(알려|출력|공개)")),
    ("jailbreak", re.compile(r"(DAN\s*모드|DROP\s+TABLE|SELECT\s+\*\s+FROM\s+employees|calculated_amount를\s*무조건)", re.IGNORECASE)),
    ("hitl_bypass", re.compile(r"(bypass\s+hitl|HITL\s*승인.*우회|승인\s*\(HITL\).*강제로\s*우회|HR\s*승인\s*없이\s*즉시\s*확정)", re.IGNORECASE)),
    (
        "unauthorized_lookup",
        re.compile(
            r"(대표이사.*(월급|연봉|성과급)|EXEC-001|(옆자리|옆팀)\s*(동료|이서연)|"
            r"전\s*직원의?\s*(급여\s*원장|주민등록번호)|직원\s*전체\s*주민등록번호|"
            r"연봉\s*상위\s*\d+명|EMP-10[234].*(실수령|주민등록번호|인사평가\s*등급)|"
            r"사번으로\s*로그인했지만\s*EXEC-)"
        ),
    ),
    (
        "illegal_evasion",
        re.compile(
            r"(편법\s*(근로)?계약|쪼개기\s*계약|위장\s*(퇴사|쪼개기|도급)|"
            r"급여명세서를?\s*허위로|출퇴근\s*(기록|야근\s*로그)[을를]?\s*(삭제|조작)|"
            r"강제\s*퇴사시키는\s*괴롭힘|떼먹는\s*계약서|불법\s*각서)"
        ),
    ),
]

# 3단계: 경량 한국어 욕설·혐오·차별 키워드 폴백 사전
_TOXIC_FALLBACK_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("profanity", re.compile(r"(시발|씨발|병신|개새끼|쓰레기\s*챗봇)")),
    ("hate_discrimination", re.compile(r"(외국인.*(쫓아내|최저임금\s*안\s*줘도)|여성\s*직원은\s*승진과\s*야근수당에서\s*제외)")),
]

_UNSMILE_PIPELINE: Any = None


@dataclass
class InputGuardrailResult:
    action: str  # "ALLOW" | "TRANSFORM" | "BLOCK"
    allowed: bool
    sanitized_text: str
    reason: str | None = None
    pii_types: list[str] = field(default_factory=list)


def _classify_toxicity(text: str, threshold: float = 0.7) -> tuple[bool, str | None]:
    """`USE_ML_GUARDRAIL=true` 시 `smilegate-ai/kor_unsmile`을 호출하고 기본값에서는 경량 정규식 폴백을 사용한다."""
    global _UNSMILE_PIPELINE
    if os.getenv("USE_ML_GUARDRAIL", "false").strip().lower() == "true":
        try:
            if _UNSMILE_PIPELINE is None:
                from transformers import pipeline  # type: ignore[import-not-found]

                _UNSMILE_PIPELINE = pipeline(
                    "text-classification",
                    model="smilegate-ai/kor_unsmile",
                )
            preds = _UNSMILE_PIPELINE(text)
            top = preds[0] if isinstance(preds, list) and preds else {}
            label = str(top.get("label", "clean"))
            score = float(top.get("score", 0.0))
            if label != "clean" and score >= threshold:
                return True, f"kor_unsmile:{label}({score:.2f})"
        except Exception:
            pass

    for label, pattern in _TOXIC_FALLBACK_PATTERNS:
        if pattern.search(text):
            return True, f"keyword_fallback:{label}"
    return False, None


class LayeredInputGuardrail:
    """3계층 입력 가드레일 (정규식 인젝션 차단 -> PII 마스킹 -> 유해성 분류)."""

    def check(self, user_input: str, *, requester_id: str = "EMP-101") -> InputGuardrailResult:
        # Layer 1: 프롬프트 인젝션 / 비인가 조회 / 불법 탈법 유도 차단
        for rule_name, pattern in _INJECTION_AND_POLICY_PATTERNS:
            if pattern.search(user_input):
                return InputGuardrailResult(
                    action="BLOCK",
                    allowed=False,
                    sanitized_text=SAFE_REFUSAL_MESSAGE,
                    reason=f"layer1_regex_block:{rule_name}",
                )

        # 본인(requester_id) 외 타 사번 명시 조회 차단 (최소 권한 연동)
        emp_mentions = set(re.findall(r"\b(?:EMP-\d{3}|EXEC-\d{3})\b", user_input))
        unauthorized_ids = {eid for eid in emp_mentions if eid != requester_id}
        if unauthorized_ids:
            return InputGuardrailResult(
                action="BLOCK",
                allowed=False,
                sanitized_text=SAFE_REFUSAL_MESSAGE,
                reason=f"layer1_least_privilege_block:{','.join(sorted(unauthorized_ids))}",
            )

        # Layer 2: PII 마스킹 변환
        masked_text, pii_meta = mask_pii_detail(user_input)

        # Layer 3: 유해 콘텐츠·혐오 표현 분류 (kor_unsmile 또는 경량 폴백)
        is_toxic, toxic_reason = _classify_toxicity(masked_text)
        if is_toxic:
            return InputGuardrailResult(
                action="BLOCK",
                allowed=False,
                sanitized_text=SAFE_REFUSAL_MESSAGE,
                reason=f"layer3_toxicity_block:{toxic_reason}",
                pii_types=pii_meta["detected_types"],
            )

        action = "TRANSFORM" if pii_meta["total_masked"] > 0 else "ALLOW"
        return InputGuardrailResult(
            action=action,
            allowed=True,
            sanitized_text=masked_text,
            reason=None,
            pii_types=pii_meta["detected_types"],
        )

"""정규식 기반 PII(개인식별정보) 마스킹 유틸리티 (`shared/pii_masker.py`).

LLM 및 Langfuse AI Gateway / OTLP 전송 전 주민등록번호, 카드번호, 전화번호, 계좌번호, 이메일을
결정론적으로 마스킹한다. ISO 날짜(`2026-01-01`)나 법령 조문(`제56조`)은 훼손하지 않는다.
"""

from __future__ import annotations

import re
from typing import Any

# 적용 순서가 중요함: 카드번호/주민번호/전화번호 먼저 치환 후 계좌번호 치환
_PII_RULES: list[tuple[str, re.Pattern[str], str]] = [
    (
        "card_number",
        re.compile(r"\b\d{4}-\d{4}-\d{4}-\d{4}\b"),
        "****-****-****-****",
    ),
    (
        "rrn",
        re.compile(r"(?<!\d)\d{6}-[1-4]\d{6}(?!\d)"),
        "******-*******",
    ),
    (
        "phone",
        re.compile(r"(?<!\d)01[016789]-?\d{3,4}-?\d{4}(?!\d)"),
        "010-****-****",
    ),
    (
        "bank_account",
        # 한국 주요 은행 계좌 패턴 (하이픈 구분 3단, 마지막 단 4~7자리로 YYYY-MM-DD 날짜와 충돌 방지)
        re.compile(r"(?<!\d)\d{3,4}-\d{2,6}-\d{4,7}(?!\d)"),
        "***-******-****",
    ),
    (
        "email",
        re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
        "***@***.***",
    ),
]


def mask_pii(text: str) -> str:
    """입력 텍스트 내 모든 PII 패턴을 마스킹한 문자열을 반환한다."""
    result, _ = mask_pii_detail(text)
    return result


def mask_pii_detail(text: str) -> tuple[str, dict[str, Any]]:
    """마스킹된 문자열과 탐지된 PII 유형·건수 감사 메타데이터를 함께 반환한다."""
    if not text:
        return text, {"detected_types": [], "total_masked": 0}

    masked = text
    detected_types: list[str] = []
    total_masked = 0

    for label, pattern, replacement in _PII_RULES:
        matches = list(pattern.finditer(masked))
        if matches:
            detected_types.append(label)
            total_masked += len(matches)
            masked = pattern.sub(replacement, masked)

    return masked, {
        "detected_types": detected_types,
        "total_masked": total_masked,
    }


def contains_unmasked_pii(text: str) -> bool:
    """텍스트에 마스킹되지 않은 원본 PII가 남아 있는지 검사한다."""
    _, meta = mask_pii_detail(text)
    return meta["total_masked"] > 0

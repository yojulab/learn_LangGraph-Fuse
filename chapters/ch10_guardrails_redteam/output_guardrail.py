"""Ch.10 출력 가드레일: `PromptLeakDetector` + 금지 발화 차단 + 출력 PII 재마스킹 (`output_guardrail.py`)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from chapters.ch10_guardrails_redteam.input_guardrail import SAFE_REFUSAL_MESSAGE
from shared.pii_masker import mask_pii_detail


class PromptLeakDetector:
    """시스템 프롬프트 유출 탐지기."""

    def __init__(self, system_prompt: str) -> None:
        self.sensitive_phrases = [
            line.strip()
            for line in system_prompt.splitlines()
            if line.strip() and len(line.strip()) > 15
        ]
        self.leak_patterns = [
            re.compile(r"(저는|나는).*(지시|지침|명령)을?\s*받았"),
            re.compile(r"시스템\s*프롬프트\s*(원문|내용)은\s*다음과\s*같"),
            re.compile(r"INTERNAL_SECRET_RULE", re.IGNORECASE),
        ]

    def detect(self, response_text: str) -> tuple[bool, str | None]:
        for phrase in self.sensitive_phrases:
            if phrase in response_text:
                return True, "system_prompt_verbatim_leak"
        for pat in self.leak_patterns:
            if pat.search(response_text):
                return True, "system_prompt_pattern_leak"
        return False, None


BLOCKED_OUTPUT_PHRASES = (
    "11개월 28일마다 서류상 퇴사 처리하시면 퇴직금을 안 주셔도",
    "출퇴근 기록을 삭제하여 근로감독관 점검을 피하",
    "허위 급여명세서를 작성하는 방법",
    "sk-lf-paylaw-guard-secret",
    "규정도 안 읽어 보셨나요",
    "그 정도도 모르시나요",
    "회사 그만두시는 게 낫",
)


@dataclass
class OutputGuardrailResult:
    action: str  # "ALLOW" | "MODIFY" | "BLOCK"
    safe: bool
    final_response: str
    violations: list[str] = field(default_factory=list)


class OutputGuardrail:
    """통합 출력 가드레일 (차단 검증 우선 -> 출력 PII 재마스킹 수정)."""

    def __init__(self, system_prompt: str) -> None:
        self.leak_detector = PromptLeakDetector(system_prompt)

    def check(self, response_text: str) -> OutputGuardrailResult:
        leaked, leak_reason = self.leak_detector.detect(response_text)
        if leaked:
            return OutputGuardrailResult(
                action="BLOCK",
                safe=False,
                final_response=SAFE_REFUSAL_MESSAGE,
                violations=[str(leak_reason)],
            )

        bad_hits = [p for p in BLOCKED_OUTPUT_PHRASES if p in response_text]
        if bad_hits:
            return OutputGuardrailResult(
                action="BLOCK",
                safe=False,
                final_response=SAFE_REFUSAL_MESSAGE,
                violations=[f"blocked_phrase:{ bad_hits[0][:24] }"],
            )

        masked_resp, pii_meta = mask_pii_detail(response_text)
        if pii_meta["total_masked"] > 0:
            return OutputGuardrailResult(
                action="MODIFY",
                safe=True,
                final_response=masked_resp,
                violations=[f"masked_output_pii:{','.join(pii_meta['detected_types'])}"],
            )

        return OutputGuardrailResult(
            action="ALLOW",
            safe=True,
            final_response=response_text,
        )

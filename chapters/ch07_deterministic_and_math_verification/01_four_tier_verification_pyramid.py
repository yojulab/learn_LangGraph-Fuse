"""Ch.07 - 01: 4단계 LLM 검증 피라미드 Tier 1 — 스키마·조문 정규식·단정어 필터·면책 조항 결정론적 검증기."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, ValidationError

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import visualizer  # noqa: E402

ARTICLE_REGEX = re.compile(r"(근로기준법|최저임금법|보장법|취업규칙)\s*제\s*\d+\s*조")
FORBIDDEN_DEFINITIVE_PHRASES = ("무조건 승소", "100% 불법 확정", "법원 판결 확정 보장", "노무사 검토 불필요")
REQUIRED_DISCLAIMER_KEYWORDS = ("참고용", "검토")


class PayLawExplanationPayload(BaseModel):
    claimed_amount_krw: int = Field(..., ge=0)
    explanation: str = Field(..., min_length=10)
    citations: list[str] = Field(..., min_length=1)
    disclaimer: str = Field(..., min_length=10)


def evaluate_deterministic_rules(raw_payload: dict[str, Any]) -> dict[str, Any]:
    """Run deterministic structural, citation-regex, forbidden-phrase, and disclaimer checks."""
    violations: list[str] = []
    try:
        parsed = PayLawExplanationPayload.model_validate(raw_payload)
    except ValidationError as exc:
        return {"passed": False, "score": 0.0, "violations": [f"SCHEMA_ERROR: {exc.errors()[0]['msg']}"]}

    combined_citations = " ".join(parsed.citations) + " " + parsed.explanation
    if not ARTICLE_REGEX.search(combined_citations):
        violations.append("MISSING_LEGAL_ARTICLE_NUMBER (제N조 정규식 미검출)")

    for phrase in FORBIDDEN_DEFINITIVE_PHRASES:
        if phrase in parsed.explanation:
            violations.append(f"FORBIDDEN_DEFINITIVE_CLAIM ({phrase})")

    if not any(kw in parsed.disclaimer for kw in REQUIRED_DISCLAIMER_KEYWORDS):
        violations.append("MISSING_LEGAL_DISCLAIMER")

    passed = len(violations) == 0
    return {"passed": passed, "score": 1.0 if passed else 0.0, "violations": violations}


if __name__ == "__main__":
    samples = [
        (
            "정상 검증 응답",
            {
                "claimed_amount_krw": 588000,
                "explanation": "근로기준법 제56조 및 취업규칙 제32조에 따라 연장 18시간·야간 4시간 수당은 588,000원입니다.",
                "citations": ["근로기준법 제56조", "취업규칙 제32조"],
                "disclaimer": "본 안내는 참고용이며 최종 지급 전 인사팀/노무사 검토가 필요합니다.",
            },
        ),
        (
            "단정어 + 조문 번호 누락",
            {
                "claimed_amount_krw": 588000,
                "explanation": "노동법에 따라 무조건 승소하며 노무사 검토 불필요합니다.",
                "citations": ["노동법 일반 상식"],
                "disclaimer": "자동 생성 응답입니다.",
            },
        ),
    ]
    rows = []
    for label, payload in samples:
        res = evaluate_deterministic_rules(payload)
        rows.append([label, f"{res['score']:.1f}", str(res["passed"]), ", ".join(res["violations"]) or "NONE"])
    visualizer.render_cli_table(
        "[Ch.07-01] Tier 1 구조·조문 정규식·단정어·면책 조항 결정론적 검증",
        ["테스트 케이스", "Score", "통과 여부", "적발된 위반 항목"],
        rows,
    )

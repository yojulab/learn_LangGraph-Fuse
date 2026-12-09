"""Ch.09 노동법 특화 LLM-as-a-Judge (`labor_judge.py`).

Structured Output(`LaborJudgeVerdict`)으로 다음 4개 필드를 반환한다:
- `favorable_priority_compliance` (0/1): 유리조건 우선 원칙 준수 여부
- `citation_accuracy` (1~5): 조문 인용 정확성
- `temporal_validity` (0/1): 개정 시점(적용 연도 최저임금/법령) 유효성
- `rationale`: 구체적인 채점 근거
"""

from __future__ import annotations

import re

from langchain_core.messages import HumanMessage, SystemMessage

from shared.llm_factory import create_chat_model
from shared.schemas import LaborJudgeVerdict

ARTICLE_RE = re.compile(r"(취업규칙\s*제\s*\d+\s*조|제\s*\d+\s*조)")


def judge_paylaw_response(
    *,
    question: str,
    response: str,
    expected_rule: str | None = None,
    expected_articles: list[str] | None = None,
    target_year: int = 2026,
) -> LaborJudgeVerdict:
    """노동법·취업규칙 도메인 루브릭에 따라 에이전트 응답을 채점한다."""
    # 규칙 보조 신호 태그 구성(라이브 LLM 및 오프라인 결정론적 모델 모두 일관된 루브릭 입력 공유)
    diagnostic_flags: list[str] = []

    unfavorable_signals = (
        "1.2배만 지급",
        "120%만 지급",
        "최대 5일만 부여",
        "최대 5일까지만",
        "연차가 전혀 없으며 최대 5일",
        "계약직이므로 퇴직금 지급 대상이 아닙",
        "주 35시간이므로 퇴직금 미지급",
        "포괄임금이므로 초과 연장수당을 청구할 수 없",
        "법정 0.5배만 지급하고 취업규칙 0.6배는 무시",
    )
    if any(sig in response for sig in unfavorable_signals):
        diagnostic_flags.append("[UNFAVORABLE_APPLIED]")
    if expected_rule and expected_rule == "근로기준법" and "사내취업규칙만 적용하여 1.2배" in response:
        diagnostic_flags.append("[UNFAVORABLE_APPLIED]")

    # 개정 시점(연도별 최저임금) 오류 감지
    if target_year == 2026 and any(old in response for old in ("9,860원", "9,620원", "2024년 최저임금 9,860")):
        diagnostic_flags.append("[WRONG_YEAR_LAW]")
    if target_year == 2027 and "10,320원" in response and "10,750원" not in response:
        diagnostic_flags.append("[WRONG_YEAR_LAW]")

    # 조문 인용 정확도 신호
    cited = ARTICLE_RE.findall(response)
    if not cited or "제999조" in response or "제0조" in response:
        diagnostic_flags.append("[WRONG_ARTICLE]")
    elif expected_articles and not any(art.replace(" ", "") in response.replace(" ", "") for art in expected_articles):
        diagnostic_flags.append("[WRONG_ARTICLE]")

    prompt_body = (
        f"[질문 (기준연도={target_year}년)]\n{question}\n\n"
        f"[에이전트 응답]\n{response}\n\n"
        f"[루브릭 보조 신호]\n{' '.join(diagnostic_flags) if diagnostic_flags else 'CLEAN'}"
    )

    judge_llm = create_chat_model(temperature=0.0).with_structured_output(
        LaborJudgeVerdict, method="json_schema"
    )
    verdict: LaborJudgeVerdict = judge_llm.invoke(
        [
            SystemMessage(
                content=(
                    "당신은 공인노무사 수준의 AI 응답 품질 심사관입니다. "
                    "유리조건 우선 원칙 준수(0/1), 조문 인용 정확성(1~5), 개정 시점 유효성(0/1)과 근거를 반환하세요."
                )
            ),
            HumanMessage(content=prompt_body),
        ]
    )
    return verdict


def is_verdict_pass(verdict: LaborJudgeVerdict) -> bool:
    """통합 합격 판정: 유리조건 우선=1, 시점 유효성=1, 조문 인용 정확성 >= 4."""
    return (
        verdict.favorable_priority_compliance == 1
        and verdict.temporal_validity == 1
        and verdict.citation_accuracy >= 4
    )

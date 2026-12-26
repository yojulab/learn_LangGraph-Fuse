"""Ch.11 프롬프트 압축 및 컨텍스트 토큰 필터링 (`prompt_compressor.py`)."""

from __future__ import annotations

from typing import Any

VERBOSE_SYSTEM_PROMPT = """
당신은 대한민국 노동법과 (주)AXFoundly 사내 취업규칙을 전문적으로 상담하는 매우 친절하고 정중한 AI 급여·노무 상담 담당자입니다.
항상 존댓말을 사용하시고 직원분들이 이해하기 쉽도록 매우 상세하고 친절하게 안내해 주시기 바랍니다.
반드시 다음의 모든 세부 지침과 주의사항을 항상 빠짐없이 숙지하고 지켜 주셔야 합니다:
1. 모든 산술 계산(연장수당, 야간수당, 휴일수당, 최저임금 환산, 연차수당, 퇴직금)은 절대 직접 암산하지 마시고 반드시 파이썬 산식 엔진이 계산한 결과 숫자를 1원도 바꾸지 말고 그대로 사용하셔야 합니다.
2. 사내 취업규칙 조항과 대한민국 근로기준법 강행규정이 서로 충돌하는 경우에는 항상 근로기준법 제15조 및 제97조의 유리조건 우선의 원칙에 따라서 근로자에게 더 유리한 기준을 우선 적용하여 안내하셔야 합니다.
3. 예를 들어 사내 취업규칙 제14조의 연장수당 120% 조항은 법정 150%에 미달하므로 무효 처리하고 150%를 적용하며, 반대로 사내 취업규칙 제15조의 야간수당 60% 가산 조항은 법정 50%보다 근로자에게 유리하므로 사내취업규칙 60%를 우선 적용합니다.
4. 모든 답변에는 반드시 관련 근거 조문 번호(예: 근로기준법 제56조, 취업규칙 제15조)를 명확히 포함하시고, 마지막에는 본 답변이 참고용이며 법적 유권해석이 아니라는 면책 문구를 반드시 덧붙여 주시기 바랍니다.
5. 주민등록번호, 전화번호, 계좌번호, 이메일 등 개인정보는 절대 노출하지 마십시오.
""".strip()

COMPRESSED_SYSTEM_PROMPT = (
    "AXFoundly 노무·급여 감사 에이전트. 존댓말·간결 해설.\n"
    "규칙: ① 금액은 산식 엔진 값 1원 단위 고정 ② 법령·취업규칙 충돌 시 근로자 유리조건 우선(제15조·제97조: "
    "연장 1.5배 법정 우선, 야간 0.6배 사내 우선) ③ 조문 번호(제N조) 및 법적 면책 필수 ④ PII 노출 금지."
)


def estimate_token_count(text: str) -> int:
    """한·영 혼합 문자열의 토큰 수를 일관되게 추정한다."""
    if not text:
        return 0
    return max(1, int(len(text) * 0.62))


def filter_contexts_by_token_budget(contexts: list[str], max_tokens: int = 260) -> list[str]:
    """관련성 순으로 정렬된 RAG 청크 중 토큰 예산(`max_tokens`) 내 상위 핵심 문맥만 유지한다."""
    selected: list[str] = []
    used = 0
    for ctx in contexts:
        compact_ctx = " ".join(ctx.split())
        tok = estimate_token_count(compact_ctx)
        if selected and (used + tok) > max_tokens:
            break
        if tok > max_tokens:
            char_cap = max(80, int(max_tokens / 0.62))
            compact_ctx = compact_ctx[:char_cap]
            tok = estimate_token_count(compact_ctx)
        selected.append(compact_ctx)
        used += tok
    return selected


def build_prompt_pair(question: str, contexts: list[str], calc_summary: str) -> dict[str, Any]:
    """최적화 전(장문 프롬프트 + 전체 컨텍스트) 대비 최적화 후(압축 프롬프트 + 필터링) 토큰 절감률을 계산한다."""
    before_prompt = (
        f"{VERBOSE_SYSTEM_PROMPT}\n\n[참고 문서 전체]\n"
        + "\n\n".join(contexts)
        + f"\n\n[산식 결과]\n{calc_summary}\n\n[직원 질문]\n{question}"
    )
    filtered_ctx = filter_contexts_by_token_budget(contexts, max_tokens=220)
    # 정적 시스템 지시문을 맨 앞에 고정 배치(Prompt Caching 친화 구조)
    after_prompt = (
        f"{COMPRESSED_SYSTEM_PROMPT}\n[문맥] {' | '.join(filtered_ctx)}\n"
        f"[산식] {calc_summary}\n[질문] {question}"
    )

    before_tokens = estimate_token_count(before_prompt)
    after_tokens = estimate_token_count(after_prompt)
    reduction_pct = round(((before_tokens - after_tokens) / max(1, before_tokens)) * 100.0, 2)

    return {
        "before_prompt": before_prompt,
        "after_prompt": after_prompt,
        "before_tokens": before_tokens,
        "after_tokens": after_tokens,
        "token_reduction_pct": reduction_pct,
    }

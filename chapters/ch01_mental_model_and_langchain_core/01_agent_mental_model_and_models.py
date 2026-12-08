"""Ch.01 - 01: 에이전트 3대 요소(두뇌·신경계·손) 및 사내 vLLM vs 상용 LLM 추상화 · 구조화 출력 실습."""

from __future__ import annotations

import sys
from pathlib import Path

from pydantic import BaseModel, Field

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import ai_provider  # noqa: E402
import config  # noqa: E402
import paylaw_core  # noqa: E402
import visualizer  # noqa: E402


class StructuredLegalBrief(BaseModel):
    """Pydantic schema corresponding to `with_structured_output` for Ch.07 verification readiness."""

    citation: str = Field(..., description="근거 법령 또는 취업규칙 조문 번호")
    rule_summary: str = Field(..., description="핵심 규범 해석 요약")
    requires_human_review: bool = Field(default=False, description="인사팀/노무사 검토 필요 여부")
    disclaimer: str = Field(..., description="법적 면책 안내 문구")


def run_hybrid_provider_demo() -> dict[str, object]:
    """Demonstrate Brain(LLM) + Nervous System(Router) + Hands(Calculator/Law DB) & Hybrid LLM routing."""
    # 1. 민감 급여 데이터용 온프레미스 vLLM 프로바이더 (오프라인 폴백 내장)
    payroll_vllm = ai_provider.get_ai_provider(
        provider="vllm" if config.AI_PROVIDER != "offline" else "offline",
        model=config.VLLM_PAYROLL_MODEL,
        base_url=config.VLLM_PAYROLL_BASE_URL,
    )
    # 2. 비식별 법령 해석용 프로바이더
    legal_llm = ai_provider.get_ai_provider()

    # 3. 손(Hands): 결정론적 급여 산식 & 법령 조회
    calc = paylaw_core.calculate_overtime_pay(
        hourly_wage=20000,
        overtime_hours=18.0,
        night_hours=4.0,
        night_bonus_rate=0.6,  # (주)넥스트워크 취업규칙 제32조 유리조건(60%)
    )
    law_hits = paylaw_core.search_labor_law("연장근로 야간근로 가산 56조", top_k=1)

    # 4. 두뇌(Brain): 구조화 JSON 스키마 출력 강제 (`with_structured_output` 패턴)
    brief = legal_llm.chat_structured(
        prompt=f"조문: {law_hits[0]['article_id']} / 수당 계산 합계: {calc.total_allowance:,}원 해설",
        response_model=StructuredLegalBrief,
    )

    return {
        "payroll_provider": f"{payroll_vllm.provider_name}:{payroll_vllm.model}",
        "legal_provider": f"{legal_llm.provider_name}:{legal_llm.model}",
        "overtime_18h_night_4h_krw": calc.total_allowance,
        "applied_night_rate": calc.applied_night_bonus_rate,
        "structured_brief": brief.model_dump(),
    }


if __name__ == "__main__":
    result = run_hybrid_provider_demo()
    visualizer.render_cli_table(
        "[Ch.01-01] 에이전트 3대 요소 & 하이브리드 LLM 추상화 점검",
        ["항목", "결과"],
        [[k, str(v)] for k, v in result.items()],
    )

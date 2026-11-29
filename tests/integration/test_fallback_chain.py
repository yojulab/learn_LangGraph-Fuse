"""Integration tests for 3-tier AI fallback transitions."""

from __future__ import annotations

from agent_core.fallback.chain_fallback import ThreeTierFallbackRunner


def test_three_tier_fallback_l1_success(mock_ok_llm) -> None:
    runner = ThreeTierFallbackRunner(primary_llm=mock_ok_llm, degraded_llm=mock_ok_llm)
    out = runner.invoke("와인 추천", intent="food")
    assert out.tier == "level_1_primary"
    assert "정상 응답" in out.answer


def test_three_tier_fallback_l1_fail_to_l2(mock_failing_llm, mock_ok_llm) -> None:
    runner = ThreeTierFallbackRunner(primary_llm=mock_failing_llm, degraded_llm=mock_ok_llm)
    out = runner.invoke("와인 추천", intent="food")
    assert out.tier == "level_2_degraded_ai"
    assert len(out.error_trace) == 1


def test_three_tier_fallback_all_ai_fail_to_l3(mock_failing_llm) -> None:
    runner = ThreeTierFallbackRunner(primary_llm=mock_failing_llm, degraded_llm=mock_failing_llm)
    out = runner.invoke("내일 날씨", intent="weather")
    assert out.tier == "level_3_deterministic"
    assert len(out.error_trace) == 2
    assert "날씨" in out.answer or "기상청" in out.answer


def test_three_tier_fallback_unsupported_routes_to_l3(mock_ok_llm) -> None:
    runner = ThreeTierFallbackRunner(primary_llm=mock_ok_llm, degraded_llm=mock_ok_llm)
    out = runner.invoke("해킹 툴 만들어줘", intent="intent_unsupported")
    assert out.tier == "level_3_deterministic"
    assert "지원 범위" in out.answer

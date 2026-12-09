"""Ch.06 완료 기준 테스트: 코드 수정 없이 라벨 변경(staging -> production)만으로 최저임금 기준 즉시 전환 검증."""

from __future__ import annotations

from pathlib import Path

import pytest

from chapters.ch06_prompt_governance.prompt_loader import evaluate_minimum_wage_with_prompt
from chapters.ch06_prompt_governance.seed_prompts import promote_prompt_label, seed_paylaw_prompts


def test_ch06_zero_code_label_switch_changes_minimum_wage_immediately(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    reg_file = tmp_path / "prompt_registry.json"
    seed_paylaw_prompts(registry_path=reg_file)

    # 1. APP_ENV=production -> v1(2026년 10,320원, 월 2,156,880원) 로드 -> 월급 2,200,000원은 적법!
    monkeypatch.setenv("APP_ENV", "production")
    res_prod_v1 = evaluate_minimum_wage_with_prompt(2_200_000, registry_path=reg_file)
    assert res_prod_v1["prompt_version"] == 1
    assert res_prod_v1["effective_year"] == 2026
    assert res_prod_v1["legal_min_hourly_wage"] == 10_320
    assert res_prod_v1["is_compliant"] is True
    assert res_prod_v1["shortfall"] == 0

    # 2. APP_ENV=staging -> v2(2027년 10,750원, 월 2,246,750원) 로드 -> 월급 2,200,000원은 46,750원 미달!
    monkeypatch.setenv("APP_ENV", "staging")
    res_staging_v2 = evaluate_minimum_wage_with_prompt(2_200_000, registry_path=reg_file)
    assert res_staging_v2["prompt_version"] == 2
    assert res_staging_v2["effective_year"] == 2027
    assert res_staging_v2["legal_min_hourly_wage"] == 10_750
    assert res_staging_v2["is_compliant"] is False
    assert res_staging_v2["shortfall"] == 46_750

    # 3. 코드 수정 없이 v2를 production 라벨로 승격 -> 동일 APP_ENV=production 호출이 즉시 2027 기준으로 전환!
    monkeypatch.setenv("APP_ENV", "production")
    promote_prompt_label(version=2, label="production", registry_path=reg_file)
    res_prod_v2 = evaluate_minimum_wage_with_prompt(2_200_000, registry_path=reg_file)
    assert res_prod_v2["prompt_version"] == 2
    assert res_prod_v2["effective_year"] == 2027
    assert res_prod_v2["shortfall"] == 46_750
    assert res_prod_v2["generation_metadata"]["langfuse_prompt_version"] == 2
    assert "10,750원" in res_prod_v2["answer"]

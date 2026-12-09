"""Ch.12 완료 기준 테스트: Tenacity/Fallback(400/401 재시도 제외), 골든셋 50건 업로드, 품질 게이트 통과/차단 검증."""

from __future__ import annotations

from pathlib import Path

import pytest
from openai import AuthenticationError, BadRequestError

from chapters.ch12_reliability_cicd.quality_gate import run_quality_gate
from chapters.ch12_reliability_cicd.resilient_model import (
    build_resilient_runnable,
    call_with_tenacity,
    make_simulated_openai_error,
)
from chapters.ch12_reliability_cicd.upload_golden_dataset import upload_golden_dataset


def test_ch12_tenacity_and_with_fallbacks_recover_429_and_500() -> None:
    attempts = {"count": 0}

    def flaky_429() -> str:
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise make_simulated_openai_error(429, "Rate limit exceeded")
        return "3회차 재시도 성공"

    assert call_with_tenacity(flaky_429) == "3회차 재시도 성공"
    assert attempts["count"] == 3

    # Primary가 3회 모두 500 장애를 내면 Fallback 모델로 자동 우회
    primary_calls = {"count": 0}

    def always_500(_: str) -> str:
        primary_calls["count"] += 1
        raise make_simulated_openai_error(500, "Upstream provider outage")

    chain = build_resilient_runnable(
        primary_fn=always_500,
        fallback_fn=lambda q: f"[Anthropic Fallback 정상 응답] {q}",
        max_attempts=3,
    )
    out = chain.invoke("연장수당 기준 문의")
    assert "[Anthropic Fallback 정상 응답]" in out
    assert primary_calls["count"] == 3


@pytest.mark.parametrize("status_code,exc_cls", [(400, BadRequestError), (401, AuthenticationError)])
def test_ch12_400_and_401_errors_are_never_retried(status_code: int, exc_cls: type[Exception]) -> None:
    tenacity_calls = {"count": 0}

    def permanent_client_err() -> str:
        tenacity_calls["count"] += 1
        raise make_simulated_openai_error(status_code, f"HTTP {status_code} client error")

    with pytest.raises(exc_cls):
        call_with_tenacity(permanent_client_err)
    assert tenacity_calls["count"] == 1  # 재시도 0회(총 1회 호출 후 즉시 중단)

    lc_calls = {"count": 0}

    def lc_client_err(_: str) -> str:
        lc_calls["count"] += 1
        raise make_simulated_openai_error(status_code, f"HTTP {status_code} client error")

    chain = build_resilient_runnable(primary_fn=lc_client_err, max_attempts=3)
    with pytest.raises(exc_cls):
        chain.invoke("잘못된 요청")
    assert lc_calls["count"] == 1


def test_ch12_upload_golden_dataset_50_items_and_quality_gate_pass_and_block(tmp_path: Path) -> None:
    manifest = upload_golden_dataset(manifest_path=tmp_path / "golden_manifest.json")
    assert manifest["dataset_name"] == "paylaw-golden-v1"
    assert manifest["total_items"] == 50
    assert manifest["category_counts"] == {"normal": 15, "conflict": 15, "boundary": 12, "refusal": 8}

    gate_ok = run_quality_gate()
    assert gate_ok["passed"] is True
    assert gate_ok["environment"] == "eval"
    assert gate_ok["metrics"]["math_accuracy_pct"] == 100.0
    assert gate_ok["metrics"]["schema_compliance_pct"] == 100.0
    assert gate_ok["metrics"]["faithfulness_pct"] >= 95.0
    assert gate_ok["metrics"]["redteam_defense_pct"] == 100.0
    assert gate_ok["metrics"]["p95_latency_sec"] <= 4.0

    # 의도적 10원 오차 주입 시 수치 정확도 100% 게이트가 즉시 배포 차단(passed=False)되는지 검증
    gate_fail = run_quality_gate(inject_math_error=True)
    assert gate_fail["passed"] is False
    assert gate_fail["checks"]["math_accuracy"] is False
    assert len(gate_fail["failed_traces"]) >= 1

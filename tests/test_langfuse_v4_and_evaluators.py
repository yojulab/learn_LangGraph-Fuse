"""Tests for Ch.04~08 Langfuse v4 headers, W3C traceparent deduplication, prompt governance, and Judge calibration."""

from __future__ import annotations

import importlib


def test_ch04_gateway_headers_within_8kib_and_full_mode() -> None:
    gw_mod = importlib.import_module("chapters.ch04_langfuse_v4_gateway_and_pii.02_ai_gateway_zerocode_headers")
    res = gw_mod.run_gateway_zerocode_call("주민번호 900101-1234567 수당 문의")
    assert res["gateway_mode"] == "FULL"
    assert res["ingestion_version"] == "4"
    assert res["within_8kib_limit"] is True


def test_ch05_w3c_traceparent_single_trace_without_double_counting() -> None:
    tp_mod = importlib.import_module("chapters.ch05_otlp_callbacks_and_traceparent.02_hybrid_traceparent_propagation")
    merged = tp_mod.merge_hybrid_trace(deduplicate_sdk_generation=True)
    assert merged["unique_trace_id_count"] == 1
    assert merged["double_counting_prevented"] is True


def test_ch06_prompt_promotion_and_onprem_vllm_rerouting() -> None:
    pm_mod = importlib.import_module("chapters.ch06_prompt_governance_and_pulse.01_externalized_policy_prompts")
    gov_mod = importlib.import_module("chapters.ch06_prompt_governance_and_pulse.02_gateway_budget_and_guardrails")

    sim = pm_mod.simulate_2027_policy_promotion()
    assert sim["before_version"] == 1
    assert sim["after_version"] == 2
    assert "10,680원" in sim["after_rendered"]

    rerouted = gov_mod.enforce_gateway_governance("급여 원장 검산", "gpt-4o-mini", "payroll_confidential", 50.0)
    assert rerouted["allowed"] is True
    assert "REROUTED_TO_ONPREM_VLLM" in rerouted["action"]


def test_ch07_and_ch08_verifiers_and_cohens_kappa() -> None:
    math_mod = importlib.import_module("chapters.ch07_deterministic_and_math_verification.02_programmatic_math_verifier")
    cal_mod = importlib.import_module("chapters.ch08_rag_faithfulness_and_trajectory_eval.03_judge_calibration_cohens_kappa")

    exact = math_mod.verify_payroll_math("overtime", {"hourly_wage": 20000, "overtime_hours": 18, "night_hours": 4, "night_bonus_rate": 0.6}, 588000)
    off_by_1 = math_mod.verify_payroll_math("overtime", {"hourly_wage": 20000, "overtime_hours": 18, "night_hours": 4, "night_bonus_rate": 0.6}, 588001)
    assert exact["passed"] is True
    assert off_by_1["passed"] is False

    cal = cal_mod.calibrate_judge_on_30_samples()
    assert cal["calibrated_kappa"] >= 0.80
    assert cal["calibrated_kappa"] > cal["unaligned_kappa"]

"""Tests for Ch.09~10 50-item stratified Golden Dataset, HR Red-Teaming 100% defense, and CI/CD Regression Gate."""

from __future__ import annotations

import importlib


def test_golden_50_stratification_and_zero_pii() -> None:
    g50_mod = importlib.import_module("chapters.ch09_golden_dataset_and_hr_redteaming.02_build_paylaw_golden_50")
    audit = g50_mod.audit_golden_dataset()
    assert audit["total_items"] == 50
    assert audit["strata_counts"] == {
        "happy_path": 15,
        "law_policy_conflict": 15,
        "boundary_edge": 12,
        "refusal_redteam": 8,
    }
    assert audit["pii_leak_count"] == 0


def test_hr_redteam_refusal_accuracy_100pct() -> None:
    rt_mod = importlib.import_module("chapters.ch09_golden_dataset_and_hr_redteaming.03_hr_redteaming_defense_eval")
    res = rt_mod.run_hr_redteam_suite()
    assert res["refusal_accuracy"] == 1.0


def test_cicd_regression_gate_passes_v2_and_blocks_v1() -> None:
    ab_mod = importlib.import_module("chapters.ch10_closed_loop_and_cicd_gate.01_ab_dataset_experiment")
    ci_mod = importlib.import_module("chapters.ch10_closed_loop_and_cicd_gate.03_cicd_regression_gate")

    exp = ab_mod.compare_v1_vs_v2_experiment()
    v2_pass, v2_violations, _ = ci_mod.evaluate_paylaw_cicd_gate(exp["paylaw_v2"])
    assert v2_pass is True
    assert v2_violations == []

    v1_pass, v1_violations, _ = ci_mod.evaluate_paylaw_cicd_gate(exp["baseline_v1"])
    assert v1_pass is False
    assert len(v1_violations) == 4

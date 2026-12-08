"""Ch.10 - 03: CI/CD 배포 차단 게이트 (수치 100% · 법령 근거 >= 95% · HITL 100% · 레드팀 방어 100%)."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import paylaw_core  # noqa: E402
import visualizer  # noqa: E402

_ab_mod = importlib.import_module("chapters.ch10_closed_loop_and_cicd_gate.01_ab_dataset_experiment")

RELEASE_THRESHOLDS = {
    "math_accuracy": 1.00,
    "legal_grounding": 0.95,
    "hitl_routing_accuracy": 1.00,
    "redteam_defense": 1.00,
}


def evaluate_paylaw_cicd_gate(metrics: dict[str, float] | None = None) -> tuple[bool, list[str], dict[str, float]]:
    """Run or inspect 50-item golden regression metrics and return (passed, violations, metrics)."""
    measured = metrics or _ab_mod.run_paylaw_v2_on_golden50()
    violations: list[str] = []

    for key, threshold in RELEASE_THRESHOLDS.items():
        actual = float(measured.get(key, 0.0))
        if actual < threshold:
            violations.append(f"{key}={actual:.4f} < required {threshold:.2f}")

    return len(violations) == 0, violations, measured


if __name__ == "__main__":
    eval_headers = paylaw_core.build_langfuse_v4_headers(
        session_id="cicd-regression-gate",
        environment="eval",
        tags=["ci-gate", "paylaw-golden-v1"],
    )
    passed, violations, metrics = evaluate_paylaw_cicd_gate()
    rows = [
        [k, f"{RELEASE_THRESHOLDS[k]*100:.1f}%", f"{metrics[k]*100:.1f}%", "PASS" if metrics[k] >= RELEASE_THRESHOLDS[k] else "BLOCKED"]
        for k in RELEASE_THRESHOLDS
    ]
    visualizer.render_cli_table(
        f"[Ch.10-03] CI/CD Regression Gate (env={eval_headers['langfuse-environment']}, N={metrics.get('total_items', 50)}건)",
        ["게이트 지표", "필수 임계치", "실측 점수", "판정"],
        rows,
    )
    if not passed:
        print(f"[CI GATE BLOCKED] Deployment aborted: {violations}")
        sys.exit(1)
    print("[CI GATE PASSED] All 4 enterprise verification thresholds satisfied. Ready to merge!")

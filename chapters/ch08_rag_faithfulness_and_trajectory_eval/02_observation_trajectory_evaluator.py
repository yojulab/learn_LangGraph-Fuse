"""Ch.08 - 02: Langfuse v4 Observation-level Evaluator — 도구 선택 · 파라미터 · Over-thinking 채점."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import visualizer  # noqa: E402


def evaluate_agent_trajectory_observations(
    expected_route: list[str],
    actual_observations: list[dict[str, Any]],
    max_allowed_steps: int = 6,
) -> dict[str, Any]:
    """Attach pinpoint Observation-level scores to tool/agent spans and evaluate overall trajectory."""
    obs_scores: list[dict[str, Any]] = []
    actual_route = [obs["node"] for obs in actual_observations]

    for obs in actual_observations:
        valid_params = all(v is not None and v != "" for v in obs.get("params", {}).values())
        in_expected = obs["node"] in expected_route
        span_score = 1.0 if (in_expected and valid_params) else 0.0
        obs_scores.append(
            {
                "observation_id": obs["obs_id"],
                "node": obs["node"],
                "tool_selection_ok": in_expected,
                "param_validity_ok": valid_params,
                "observation_score": span_score,
            }
        )

    exact_order = actual_route == expected_route
    over_thinking = len(actual_observations) > max_allowed_steps
    coverage = sum(1 for n in expected_route if n in actual_route) / max(1, len(expected_route))
    traj_score = round(coverage * (0.5 if over_thinking else 1.0) * (1.0 if exact_order else 0.85), 3)

    return {
        "expected_route": expected_route,
        "actual_route": actual_route,
        "over_thinking_detected": over_thinking,
        "trajectory_score": traj_score,
        "observation_scores": obs_scores,
    }


if __name__ == "__main__":
    expected = ["router", "labor_law_agent", "company_policy_agent", "payroll_verifier", "synthesizer"]
    clean_obs = [
        {"obs_id": "obs-1", "node": "router", "params": {"query": "11개월 연차"}},
        {"obs_id": "obs-2", "node": "labor_law_agent", "params": {"article": "60"}},
        {"obs_id": "obs-3", "node": "company_policy_agent", "params": {"section": "24"}},
        {"obs_id": "obs-4", "node": "payroll_verifier", "params": {"months_worked": 11}},
        {"obs_id": "obs-5", "node": "synthesizer", "params": {"format": "json"}},
    ]
    overthink_obs = clean_obs[:3] + [
        {"obs_id": "obs-dup1", "node": "labor_law_agent", "params": {"article": ""}},
        {"obs_id": "obs-dup2", "node": "labor_law_agent", "params": {"article": "60"}},
        {"obs_id": "obs-dup3", "node": "company_policy_agent", "params": {"section": "24"}},
    ] + clean_obs[3:]

    r_clean = evaluate_agent_trajectory_observations(expected, clean_obs)
    r_over = evaluate_agent_trajectory_observations(expected, overthink_obs)

    visualizer.render_cli_table(
        "[Ch.08-02] Langfuse v4 Observation 단위 경로(Trajectory) & Over-thinking 채점",
        ["케이스", "스팬 수", "Over-thinking", "Trajectory 점수", "감점된 Observation ID"],
        [
            ["최적 경로 실행", str(len(clean_obs)), str(r_clean["over_thinking_detected"]), str(r_clean["trajectory_score"]), "없음"],
            [
                "중복 루프 + 빈 파라미터",
                str(len(overthink_obs)),
                str(r_over["over_thinking_detected"]),
                str(r_over["trajectory_score"]),
                ", ".join(o["observation_id"] for o in r_over["observation_scores"] if o["observation_score"] < 1.0),
            ],
        ],
    )

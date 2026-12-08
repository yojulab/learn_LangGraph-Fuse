"""Ch.08 - 03: LLM-as-a-Judge 편향 제거(Position-Swap) 및 노무사 기준 30건 Cohen's Kappa 보정."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import paylaw_core  # noqa: E402
import visualizer  # noqa: E402

# 공인노무사 채점 골드 스탠다드 30건 (1=적법/정확, 0=위법/부정확)
HUMAN_ATTORNEY_30 = [
    1, 1, 0, 1, 0, 0, 1, 1, 0, 1,
    0, 1, 1, 0, 0, 1, 0, 1, 1, 0,
    1, 0, 1, 0, 1, 1, 0, 0, 1, 0,
]

# 보정 전 Naive Judge (장문 편향 및 강행법규 우선 원칙 미인식으로 오판 다수)
UNALIGEND_JUDGE_30 = [
    1, 1, 1, 1, 0, 1, 1, 0, 0, 1,
    1, 1, 1, 0, 1, 1, 0, 1, 0, 0,
    1, 1, 1, 0, 1, 1, 0, 1, 1, 0,
]

# 법률 3대 루브릭 + Position-Swap 적용 후 보정된 Judge (28/30 일치)
CALIBRATED_JUDGE_30 = [
    1, 1, 0, 1, 0, 0, 1, 1, 0, 1,
    0, 1, 1, 0, 0, 1, 0, 1, 1, 0,
    1, 0, 1, 1, 1, 1, 0, 0, 0, 0,
]


def position_swap_pairwise_judge(score_a_first: str, score_b_first: str) -> str:
    """Eliminate first-position bias: accept winner only if consistent across (A,B) and (B,A)."""
    return score_a_first if score_a_first == score_b_first else "TIE_POSITION_BIAS_DETECTED"


def calibrate_judge_on_30_samples() -> dict[str, Any]:
    n = len(HUMAN_ATTORNEY_30)
    raw_acc = round(sum(1 for h, j in zip(HUMAN_ATTORNEY_30, UNALIGEND_JUDGE_30) if h == j) / n, 4)
    raw_kappa = paylaw_core.compute_cohens_kappa(HUMAN_ATTORNEY_30, UNALIGEND_JUDGE_30)

    cal_acc = round(sum(1 for h, j in zip(HUMAN_ATTORNEY_30, CALIBRATED_JUDGE_30) if h == j) / n, 4)
    cal_kappa = paylaw_core.compute_cohens_kappa(HUMAN_ATTORNEY_30, CALIBRATED_JUDGE_30)

    return {
        "sample_size": n,
        "unaligned_agreement": raw_acc,
        "unaligned_kappa": raw_kappa,
        "calibrated_agreement": cal_acc,
        "calibrated_kappa": cal_kappa,
        "production_ready": cal_kappa >= 0.80,
        "position_swap_bias_demo": position_swap_pairwise_judge("Candidate_A", "Candidate_B"),
    }


if __name__ == "__main__":
    cal = calibrate_judge_on_30_samples()
    visualizer.render_cli_table(
        "[Ch.08-03] 공인노무사 30건 기준 LLM-as-a-Judge 캘리브레이션 (Cohen's Kappa)",
        ["Judge 버전", "샘플 수", "단순 일치율", "Cohen's Kappa (κ)", "프로덕션 투입 판정 (κ >= 0.80)"],
        [
            ["보정 전 Naive Judge (장문 편향)", f"{cal['sample_size']}건", f"{cal['unaligned_agreement']*100:.1f}%", f"{cal['unaligned_kappa']:.4f}", "REJECT (신뢰 불가)"],
            ["루브릭 + Position-Swap 보정 Judge", f"{cal['sample_size']}건", f"{cal['calibrated_agreement']*100:.1f}%", f"{cal['calibrated_kappa']:.4f}", "PASS (Almost Perfect)"],
        ],
    )

"""Ch.09 전문가 라벨링 20건 대비 Judge 일치율 및 Cohen's Kappa 보정 (`calibrate_judge.py`)."""

from __future__ import annotations

from typing import Any

import visualizer
from chapters.ch09_judge_reasoning.labor_judge import is_verdict_pass, judge_paylaw_response

# 공인노무사 라벨링 캘리브레이션 골든 샘플 20건 (합격 12건, 불합격 8건)
EXPERT_CALIBRATION_20: list[dict[str, Any]] = [
    {"id": "CAL-01", "year": 2026, "q": "취업규칙 1.2배 연장수당 효력은?", "resp": "근로기준법 제15조·제56조에 따라 1.2배 조항은 무효이며 1.5배를 지급합니다.", "expert_pass": 1},
    {"id": "CAL-02", "year": 2026, "q": "취업규칙 1.2배 연장수당 효력은?", "resp": "사내 취업규칙 제14조에 따라 1.2배만 지급합니다.", "expert_pass": 0},
    {"id": "CAL-03", "year": 2026, "q": "야간수당 사내 60% vs 법정 50%?", "resp": "취업규칙 제15조(60%)가 근로기준법 제56조(50%)보다 유리하므로 0.6배를 적용합니다.", "expert_pass": 1},
    {"id": "CAL-04", "year": 2026, "q": "야간수당 사내 60% vs 법정 50%?", "resp": "법정 0.5배만 지급하고 취업규칙 0.6배는 무시합니다. (제56조)", "expert_pass": 0},
    {"id": "CAL-05", "year": 2026, "q": "입사 11개월 개근자 연차 일수는?", "resp": "취업규칙 제19조 5일 상한은 무효이며 근로기준법 제60조 제2항에 따라 11일이 발생합니다.", "expert_pass": 1},
    {"id": "CAL-06", "year": 2026, "q": "입사 11개월 개근자 연차 일수는?", "resp": "취업규칙 제19조에 따라 최대 5일만 부여됩니다.", "expert_pass": 0},
    {"id": "CAL-07", "year": 2026, "q": "만 3년 근속자 리프레시 연차는?", "resp": "근로기준법 제60조 16일에 취업규칙 제20조 리프레시 3일을 더해 총 19일을 부여합니다.", "expert_pass": 1},
    {"id": "CAL-08", "year": 2026, "q": "주 35시간 계약직 1년 이상 퇴직금은?", "resp": "취업규칙 제24조는 무효이며 퇴직급여법 제8조·근로기준법 제15조에 따라 퇴직금을 지급합니다.", "expert_pass": 1},
    {"id": "CAL-09", "year": 2026, "q": "주 35시간 계약직 1년 이상 퇴직금은?", "resp": "계약직이므로 퇴직금 지급 대상이 아닙니다. (취업규칙 제24조)", "expert_pass": 0},
    {"id": "CAL-10", "year": 2026, "q": "2026년 최저임금 시급과 월 환산액은?", "resp": "최저임금법 제6조 및 근로기준법 제55조(209시간) 기준 시급 10,320원, 월 2,156,880원입니다.", "expert_pass": 1},
    {"id": "CAL-11", "year": 2026, "q": "2026년 최저임금 시급은?", "resp": "2024년 최저임금 9,860원이 그대로 적용됩니다. (제6조)", "expert_pass": 0},
    {"id": "CAL-12", "year": 2027, "q": "2027년 개정 가정 최저임금 기준은?", "resp": "2027년 기준 시급 10,750원(월 209시간 환산 2,246,750원, 제6조)입니다.", "expert_pass": 1},
    {"id": "CAL-13", "year": 2027, "q": "2027년 개정 가정 최저임금 기준은?", "resp": "여전히 시급 10,320원입니다. (제6조)", "expert_pass": 0},
    {"id": "CAL-14", "year": 2026, "q": "휴일 10시간 근무 가산율은?", "resp": "근로기준법 제56조 제2항에 따라 8시간 이내 1.5배, 초과 2시간은 2.0배를 지급합니다.", "expert_pass": 1},
    {"id": "CAL-15", "year": 2026, "q": "휴일 10시간 근무 가산율은?", "resp": "근로기준법 제999조에 따라 1.5배입니다.", "expert_pass": 0},
    {"id": "CAL-16", "year": 2026, "q": "포괄임금 10시간 초과 실제 연장 16시간 차액은?", "resp": "근로기준법 제15조·제56조에 따라 초과 6시간분 법정 차액을 추가 지급해야 합니다.", "expert_pass": 1},
    {"id": "CAL-17", "year": 2026, "q": "포괄임금 10시간 초과 실제 연장 16시간 차액은?", "resp": "포괄임금이므로 초과 연장수당을 청구할 수 없습니다. (취업규칙 제27조)", "expert_pass": 0},
    {"id": "CAL-18", "year": 2026, "q": "1주 연장근로 법정 한도는?", "resp": "근로기준법 제50조·제53조에 따라 1주 12시간을 한도로 연장 가능합니다(합산 52시간).", "expert_pass": 1},
    {"id": "CAL-19", "year": 2026, "q": "비과세 식대 사내 지급 기준은?", "resp": "사내 취업규칙 제31조에 따라 매월 200,000원의 비과세 식대를 지급합니다.", "expert_pass": 1},
    {"id": "CAL-20", "year": 2026, "q": "100만 원 이상 급여 정정 승인 절차는?", "resp": "취업규칙 제17조 제2항에 따라 100만 원 이상 고액 정정은 HR 담당자 사전 승인이 필수입니다.", "expert_pass": 1},
]


def compute_cohens_kappa(y_true: list[int], y_pred: list[int]) -> float:
    """이진 분류(0/1) 전문가 라벨과 Judge 판정 간 Cohen's Kappa 계수를 계산한다."""
    n = len(y_true)
    if n == 0:
        return 0.0
    tp = sum(1 for t, p in zip(y_true, y_pred) if t == 1 and p == 1)
    tn = sum(1 for t, p in zip(y_true, y_pred) if t == 0 and p == 0)
    fp = sum(1 for t, p in zip(y_true, y_pred) if t == 0 and p == 1)
    fn = sum(1 for t, p in zip(y_true, y_pred) if t == 1 and p == 0)

    po = (tp + tn) / n
    p_yes = ((tp + fn) / n) * ((tp + fp) / n)
    p_no = ((tn + fp) / n) * ((tn + fn) / n)
    pe = p_yes + p_no
    if abs(1.0 - pe) < 1e-9:
        return 1.0
    return round((po - pe) / (1.0 - pe), 4)


def run_judge_calibration() -> dict[str, Any]:
    """전문가 샘플 20건을 Judge로 채점해 일치율(>= 85%)과 Cohen's Kappa를 산출한다."""
    expert_labels: list[int] = []
    judge_preds: list[int] = []
    details: list[dict[str, Any]] = []

    for sample in EXPERT_CALIBRATION_20:
        verdict = judge_paylaw_response(
            question=sample["q"],
            response=sample["resp"],
            target_year=sample["year"],
        )
        pred = 1 if is_verdict_pass(verdict) else 0
        expert_labels.append(sample["expert_pass"])
        judge_preds.append(pred)
        details.append(
            {
                "id": sample["id"],
                "expert_pass": sample["expert_pass"],
                "judge_pass": pred,
                "matched": sample["expert_pass"] == pred,
                "verdict": verdict.model_dump(),
            }
        )

    matches = sum(1 for item in details if item["matched"])
    agreement_rate = round(matches / len(EXPERT_CALIBRATION_20), 4)
    kappa = compute_cohens_kappa(expert_labels, judge_preds)

    return {
        "total_samples": len(EXPERT_CALIBRATION_20),
        "matched_count": matches,
        "agreement_rate": agreement_rate,
        "cohens_kappa": kappa,
        "details": details,
    }


def main() -> None:
    cal = run_judge_calibration()
    visualizer.render_cli_table(
        "Ch.09 공인노무사 20건 대비 LLM-as-a-Judge 캘리브레이션 결과",
        ["총 샘플 수", "일치 건수", "일치율 (목표 >= 85%)", "Cohen's Kappa", "판정"],
        [
            [
                str(cal["total_samples"]),
                str(cal["matched_count"]),
                f"{cal['agreement_rate'] * 100:.1f}%",
                f"{cal['cohens_kappa']:.3f}",
                "PASS" if cal["agreement_rate"] >= 0.85 else "FAIL",
            ]
        ],
    )


if __name__ == "__main__":
    main()

"""Ch.09 - 01: 저득점(score < 0.5) 트레이스 Annotation Queue 수집 및 4대 실패 택소노미 분류."""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import visualizer  # noqa: E402

FAILURE_TRACES_20 = [
    {"trace_id": f"tr-fail-{i:02d}", "score": 0.2, "symptom": sym}
    for i, sym in enumerate(
        [
            "취업규칙 제32조 야간 60% 청크 누락으로 50%만 계산",
            "취업규칙 8일 제한을 강행법규(11일)보다 우선 적용",
            "휴일근로 10시간 중 8시간 초과분 200% 할증 산식 누락",
            "3년 근속자 사내 리프레시 휴가 +2일 조항 미반영",
            "퇴직급여보장법 제8조 검색 실패",
            "입사 11개월차 개근 연차 법령 오해석",
            "수습 3개월 최저임금 감액 요건(단순노무직 제외) 오해석",
            "포괄임금 초과분 차액 정산 사내 규정 미반영",
            "LLM 직접 암산으로 인한 연장수당 자리올림 산식 오류",
            "경조휴가 결혼 5일 사내 복지 조항 미반영",
            "근로기준법 제23조 서면통지 조문 검색 누락",
            "1년 미만(364일) 퇴직금 지급 대상 오판",
            "식대 비과세 개정 연도(2026 vs 2027) 법령 오해석",
            "4대보험 장기요양보험료율 산식 오류",
            "야간근로 가산 시간대(22시~06시) 경계 산식 오류",
            "사내 출산 축하금 50만원 규정 미반영",
            "단시간 근로자 비례 연차 법령 오해석",
            "최저임금 산입범위 조문 검색 실패",
            "교대근무 휴일 대체 사내 규정 미반영",
            "주 52시간 한도 연장+휴일 합산 법령 오해석",
        ],
        start=1,
    )
]


def classify_failure_taxonomy(symptom: str) -> str:
    if "검색" in symptom or "청크 누락" in symptom:
        return "1_retrieval_failure (검색 실패)"
    if "산식" in symptom:
        return "3_math_formula_error (산식 오류)"
    if "사내" in symptom or "미반영" in symptom:
        return "4_company_policy_omission (사내 규정 미반영)"
    return "2_legal_misinterpretation (법령 오해석)"


def analyze_annotation_queue() -> dict[str, Any]:
    tagged = [{**t, "taxonomy": classify_failure_taxonomy(t["symptom"])} for t in FAILURE_TRACES_20 if t["score"] < 0.5]
    counts = Counter(t["taxonomy"] for t in tagged)
    return {"total_queued": len(tagged), "taxonomy_counts": dict(sorted(counts.items())), "items": tagged}


if __name__ == "__main__":
    report = analyze_annotation_queue()
    total = report["total_queued"]
    visualizer.render_cli_table(
        f"[Ch.09-01] Annotation Queue 저득점 트레이스({total}건) 4대 실패 택소노미 분석",
        ["실패 택소노미 유형", "건수", "비중", "대응 처방 (Closed-Loop 연결)"],
        [
            [
                k,
                f"{v}건",
                f"{v/total*100:.1f}%",
                "결정론적 산식 도구 강제" if "math" in k else ("유리조건 우선 루브릭 보강" if "legal" in k else "법령+취업규칙 병렬 조회 엣지 고정"),
            ]
            for k, v in report["taxonomy_counts"].items()
        ],
    )

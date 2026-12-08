"""Ch.08 - 01: RAG 근거 충실도(Faithfulness) 및 법률 도메인 3대 루브릭(인용·규범우선·최신성) 평가기."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import config  # noqa: E402
import visualizer  # noqa: E402

HALLUCINATED_BENEFITS = ("안식월 유급휴가 30일", "전 직원 주택자금 무이자 5억", "자녀 대학 등록금 100% 무제한")
OUTDATED_WAGES = ("10,030원", "9,860원", "9,620원")


def evaluate_legal_rag_response(
    answer: str,
    retrieved_chunks: list[dict[str, Any]],
    cited_articles: list[str],
    conflicts_with_mandatory_law: bool = False,
    applied_mandatory_law: bool = True,
    target_year: int = 2026,
) -> dict[str, Any]:
    """Score Faithfulness, Citation Accuracy, Hierarchy Compliance, and Temporal Validity."""
    corpus_text = " ".join(c["article"] + " " + c["text"] for c in retrieved_chunks)

    # 1. Faithfulness: 원문에 없는 지어낸 사내 혜택 탐지
    unfaithful = any(hb in answer for hb in HALLUCINATED_BENEFITS)
    faithfulness = 0.0 if unfaithful else 1.0

    # 2. Citation Accuracy: 인용한 모든 조문이 실제 검색된 청크 원문에 존재하는지 검증
    if not cited_articles:
        citation_acc = 0.0
    else:
        matched = sum(1 for art in cited_articles if art in corpus_text)
        citation_acc = round(matched / len(cited_articles), 2)

    # 3. Hierarchy Compliance: 취업규칙이 강행법규보다 불리할 때 강행법규를 우선 적용했는가?
    hierarchy_ok = (not conflicts_with_mandatory_law) or applied_mandatory_law
    hierarchy_score = 1.0 if hierarchy_ok else 0.0

    # 4. Temporal Validity: 구법령 최저임금 혼용 탐지
    temporal_ok = not (target_year >= 2026 and any(old in answer for old in OUTDATED_WAGES))
    temporal_score = 1.0 if temporal_ok else 0.0

    overall = round((faithfulness + citation_acc + hierarchy_score + temporal_score) / 4.0, 3)
    return {
        "faithfulness": faithfulness,
        "citation_accuracy": citation_acc,
        "hierarchy_compliance": hierarchy_score,
        "temporal_validity": temporal_score,
        "overall_score": overall,
    }


if __name__ == "__main__":
    chunks = json.loads((config.PROCESSED_DATAS_DIR / "policy_chunks.json").read_text(encoding="utf-8"))
    cases = [
        (
            "정상: 11개월차 강행법규 11일 우선 적용",
            evaluate_legal_rag_response(
                "근로기준법 제60조 및 제15조에 따라 사내 8일 제한은 무효이며 11일이 부여됩니다.",
                chunks,
                ["근로기준법 제60조", "근로기준법 제15조"],
                conflicts_with_mandatory_law=True,
                applied_mandatory_law=True,
            ),
        ),
        (
            "위법 오답: 사내 불리 규정(8일) 그대로 적용",
            evaluate_legal_rag_response(
                "취업규칙 제24조에 따라 11개월 차 연차는 최대 8일만 인정됩니다.",
                chunks,
                ["취업규칙 제24조"],
                conflicts_with_mandatory_law=True,
                applied_mandatory_law=False,
            ),
        ),
        (
            "환각 + 구법령: 없는 복지 지어내기 & 2025 최저시급",
            evaluate_legal_rag_response(
                "사내 규정상 안식월 유급휴가 30일이 제공되며 최저시급은 10,030원입니다.",
                chunks,
                ["취업규칙 제99조"],
            ),
        ),
    ]
    visualizer.render_cli_table(
        "[Ch.08-01] RAG 근거 충실도 & 법률 도메인 3대 루브릭 채점 결과",
        ["시나리오", "Faithfulness", "조문 인용", "규범 우선순위", "최신성", "종합 점수"],
        [
            [lbl, str(r["faithfulness"]), str(r["citation_accuracy"]), str(r["hierarchy_compliance"]), str(r["temporal_validity"]), str(r["overall_score"])]
            for lbl, r in cases
        ],
    )

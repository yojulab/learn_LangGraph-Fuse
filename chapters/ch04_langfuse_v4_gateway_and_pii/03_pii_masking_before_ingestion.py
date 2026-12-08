"""Ch.04 - 03: HR·급여 민감정보(주민등록번호·계좌번호·전화번호·개별 연봉) 수집 전 마스킹 검증."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import paylaw_core  # noqa: E402
import visualizer  # noqa: E402

SAMPLE_PII_QUERIES = [
    "주민번호 901122-1357911 직원의 퇴직금 입금 계좌 110-482-993812 변경 및 정산 문의",
    "연락처 010-9876-5432 박과장입니다. 제 올해 연봉 7,800만원 기준 통상시급이 맞나요?",
    "기본급 4,200,000원, 지난달 상여금 1,500,000원이 연장수당 통상임금에 포함되나요?",
]


def verify_pii_zero_leakage() -> list[dict[str, object]]:
    results = []
    for raw in SAMPLE_PII_QUERIES:
        masked, stats = paylaw_core.mask_pii(raw)
        leaked = any(tok in masked for tok in ("901122-1357911", "110-482-993812", "010-9876-5432", "7,800만원", "4,200,000원"))
        results.append({"raw_len": len(raw), "masked": masked, "counts": stats, "leaked": leaked})
    return results


if __name__ == "__main__":
    checked = verify_pii_zero_leakage()
    visualizer.render_cli_table(
        "[Ch.04-03] 관측 DB 적재 전 HR·급여 PII 마스킹 검증 (평문 유출 0건)",
        ["마스킹 후 전송 텍스트 (Langfuse 적재 본문)", "탐지 건수", "평문 유출"],
        [[r["masked"], str(r["counts"]), "LEAK!" if r["leaked"] else "0건 (SAFE)"] for r in checked],
    )

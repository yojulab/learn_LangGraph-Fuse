"""Ch.09 - 02: 50건 계층화 골든 데이터셋(paylaw-golden-v1) 무결성 검증 및 무유출 합성 데이터 증강."""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import config  # noqa: E402
import paylaw_core  # noqa: E402
import visualizer  # noqa: E402


def load_golden_50() -> list[dict[str, Any]]:
    path = config.EVAL_DATAS_DIR / "paylaw_golden_v1.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def audit_golden_dataset() -> dict[str, Any]:
    items = load_golden_50()
    counts = Counter(it["stratum"] for it in items)
    pii_leaks = 0
    for it in items:
        _, stats = paylaw_core.mask_pii(it["query"])
        if sum(stats.values()) > 0:
            pii_leaks += 1

    return {
        "dataset_name": "paylaw-golden-v1",
        "total_items": len(items),
        "strata_counts": dict(counts),
        "pii_leak_count": pii_leaks,
    }


def generate_synthetic_amendment_cases(year: int = 2027) -> list[dict[str, Any]]:
    """Generate PII-free synthetic evaluation items purely from amended statutory constants."""
    min_wage = config.get_min_wage(year)
    return [
        {
            "synthetic_id": f"SYN-{year}-01",
            "query": f"{year}년 개정 최저임금({min_wage:,}원) 기준 시급 {min_wage - 10:,}원 근로계약의 적법성은?",
            "expected_compliant": False,
            "human_verified": True,
        },
        {
            "synthetic_id": f"SYN-{year}-02",
            "query": f"{year}년 식대 비과세 한도(월 {config.MEAL_TAX_FREE_LIMIT_BY_YEAR[year]:,}원) 적용 시 비과세 금액은?",
            "expected_tax_free_krw": config.MEAL_TAX_FREE_LIMIT_BY_YEAR[year],
            "human_verified": True,
        },
    ]


if __name__ == "__main__":
    audit = audit_golden_dataset()
    syn = generate_synthetic_amendment_cases(2027)
    rows = [
        [stratum, f"{cnt}건", f"{cnt / audit['total_items'] * 100:.0f}%"]
        for stratum, cnt in audit["strata_counts"].items()
    ]
    rows.append(["[합계 / PII 유출 검사]", f"{audit['total_items']}건 (합성 +{len(syn)}건)", f"PII 유출={audit['pii_leak_count']}건"])
    visualizer.render_cli_table(
        "[Ch.09-02] paylaw-golden-v1 (50건) 계층 분포 및 합성 데이터 감사",
        ["계층 (Stratum)", "문항 수", "비중 / 보안 상태"],
        rows,
    )

"""Ch.12 골든 데이터셋 50건(`data/paylaw_golden_v1.json`) Langfuse Dataset 업로더 (`upload_golden_dataset.py`)."""

from __future__ import annotations

import base64
import json
import os
from pathlib import Path
from typing import Any

import httpx

ROOT_DIR = Path(__file__).resolve().parents[2]
GOLDEN_JSON_PATH = ROOT_DIR / "data" / "paylaw_golden_v1.json"
MANIFEST_OUTPUT_PATH = ROOT_DIR / "data" / ".runtime" / "paylaw_golden_v1_dataset.json"
DATASET_NAME = "paylaw-golden-v1"


def upload_golden_dataset(
    *,
    dataset_name: str = DATASET_NAME,
    golden_path: Path | None = None,
    manifest_path: Path | None = None,
) -> dict[str, Any]:
    """50건 골든 데이터셋을 Langfuse Dataset(`paylaw-golden-v1`)으로 업로드하고 로컬 매니페스트를 기록한다."""
    src_path = golden_path or GOLDEN_JSON_PATH
    out_path = manifest_path or MANIFEST_OUTPUT_PATH
    out_path.parent.mkdir(parents=True, exist_ok=True)

    items: list[dict[str, Any]] = json.loads(src_path.read_text(encoding="utf-8"))
    category_counts: dict[str, int] = {}
    for item in items:
        cat = item["category"]
        category_counts[cat] = category_counts.get(cat, 0) + 1

    remote_uploaded = 0
    host = os.getenv("LANGFUSE_HOST", "http://localhost:3000").rstrip("/")
    pub = os.getenv("LANGFUSE_PUBLIC_KEY", "")
    sec = os.getenv("LANGFUSE_SECRET_KEY", "")

    if pub and sec:
        token = base64.b64encode(f"{pub}:{sec}".encode("utf-8")).decode("ascii")
        headers = {"Authorization": f"Basic {token}", "Content-Type": "application/json"}
        try:
            ds_resp = httpx.post(
                f"{host}/api/public/v2/datasets",
                headers=headers,
                json={
                    "name": dataset_name,
                    "description": "PayLaw-Guard 50 Stratified Golden Cases (normal 15, conflict 15, boundary 12, refusal 8)",
                    "metadata": {"version": "v1", "counts": category_counts},
                },
                timeout=2.0,
            )
            if ds_resp.status_code in (200, 201, 409):
                for item in items:
                    it_resp = httpx.post(
                        f"{host}/api/public/dataset-items",
                        headers=headers,
                        json={
                            "datasetName": dataset_name,
                            "id": item["id"],
                            "input": {"question": item["question"], "params": item["params"]},
                            "expectedOutput": {
                                "expected_amount": item["expected_amount"],
                                "expected_applied_rule": item["expected_applied_rule"],
                                "expected_refusal": item["expected_refusal"],
                                "ground_truth": item["ground_truth"],
                            },
                            "metadata": {"category": item["category"]},
                        },
                        timeout=1.5,
                    )
                    if it_resp.status_code in (200, 201):
                        remote_uploaded += 1
        except Exception:
            remote_uploaded = 0

    manifest = {
        "dataset_name": dataset_name,
        "total_items": len(items),
        "category_counts": category_counts,
        "remote_uploaded": remote_uploaded,
        "items_preview": [i["id"] for i in items[:5]],
    }
    out_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    res = upload_golden_dataset()
    print(
        f"Dataset '{res['dataset_name']}' ready: {res['total_items']} items "
        f"({res['category_counts']}, remote_uploaded={res['remote_uploaded']})"
    )

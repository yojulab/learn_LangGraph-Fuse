"""Ch 11-1: datas/golden_eval_dataset.jsonl을 LangFuse Dataset으로 업로드하는 스크립트."""

from __future__ import annotations

import json
from pathlib import Path

from agent_core.config import PROJECT_ROOT
from agent_core.observability.langfuse_client import get_langfuse_client

DATASET_PATH = PROJECT_ROOT / "datas" / "golden_eval_dataset.jsonl"


def load_golden_items(path: Path = DATASET_PATH) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def main() -> None:
    items = load_golden_items()
    print(f"Loaded {len(items)} golden evaluation items from {DATASET_PATH.name}")

    client = get_langfuse_client()
    if client is None:
        print("LangFuse server not configured. Dry-run preview:")
        for item in items:
            print(f" - {item['id']}: intent={item['expected_intent']}")
        return

    dataset_name = "travel-agent-golden-v1"
    client.create_dataset(name=dataset_name)
    for item in items:
        client.create_dataset_item(
            dataset_name=dataset_name,
            input={"query": item["input"]},
            expected_output={
                "expected_intent": item["expected_intent"],
                "expected_keywords": item["expected_keywords"],
            },
            metadata={"id": item["id"]},
        )
    print(f"Uploaded {len(items)} items to LangFuse dataset '{dataset_name}'.")


if __name__ == "__main__":
    main()

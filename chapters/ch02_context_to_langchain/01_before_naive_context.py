"""Ch 02-1 [Before]: 단순 f-string 문자열 결합으로 컨텍스트가 비대해지는 안티패턴."""

from __future__ import annotations

import json
from pathlib import Path

from agent_core.config import PROJECT_ROOT


def build_naive_prompt(user_query: str, history: list[str]) -> str:
    """Anti-pattern: dump all history and all examples into a single f-string."""
    examples_path = PROJECT_ROOT / "datas" / "few_shot_examples.json"
    all_examples = json.loads(examples_path.read_text(encoding="utf-8"))
    examples_blob = "\n".join(f"Q: {ex['input']}\nA: {ex['output']}" for ex in all_examples)
    history_blob = "\n".join(history)
    return (
        "당신은 어시스턴트입니다.\n"
        f"[전체 예시]\n{examples_blob}\n\n"
        f"[전체 대화 이력]\n{history_blob}\n\n"
        f"[질문]\n{user_query}"
    )


if __name__ == "__main__":
    long_history = [f"이전 발화 {i}: 불필요한 잡담 및 중복 컨텍스트..." for i in range(25)]
    prompt_text = build_naive_prompt("버터 갈릭 쉬림프 와인 추천", long_history)
    print(f"[Before] Naive prompt char length: {len(prompt_text)}")

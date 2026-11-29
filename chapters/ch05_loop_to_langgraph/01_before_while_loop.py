"""Ch 05-1 [Before]: Python while 문 기반의 불안정한 생성-검증 루프 안티패턴."""

from __future__ import annotations


def naive_while_loop(task: str, max_retries: int = 3) -> str:
    """Anti-pattern: state, critique, and retry count are tangled in local variables."""
    iteration = 0
    draft = ""
    while iteration < max_retries:
        iteration += 1
        draft = f"초안 v{iteration}: {task}"
        if iteration >= 2:
            return draft
    return draft


if __name__ == "__main__":
    print("[Before while loop]:", naive_while_loop("제주도 1박 2일 일정 요약"))

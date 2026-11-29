"""Ch 10-2: staging/production 라벨 기반 무중단 프롬프트 동기화 및 로컬 폴백 검증."""

from __future__ import annotations

from agent_core.observability.langfuse_client import get_langfuse_client
from agent_core.prompts.loader import PromptLoader


def main() -> None:
    client = get_langfuse_client()
    loader = PromptLoader(langfuse_client=client)

    for label in ("staging", "production"):
        spec, source = loader.load("intent", label=label, prefer_remote=True)
        print(f"label={label:10s} -> source={source:14s}, version={spec.version}")


if __name__ == "__main__":
    main()

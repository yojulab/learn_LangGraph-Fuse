"""Ch 03-2: LangFuse 원격 프롬프트 장애 시 로컬 YAML 폴백 및 비지원 의도 대응 실습."""

from __future__ import annotations

from agent_core.prompts.loader import PromptLoader
from agent_core.skills.fallback_rules import intent_unsupported_response


class BrokenLangFuseClient:
    """Simulated unreachable LangFuse server."""

    def get_prompt(self, name: str, label: str = "production") -> None:
        raise ConnectionError("LangFuse server unreachable")


def main() -> None:
    loader = PromptLoader(langfuse_client=BrokenLangFuseClient())
    spec, source = loader.load("fallback_lite", prefer_remote=True)
    print(f"Prompt '{spec.name}' loaded via: {source}")

    unsupported = intent_unsupported_response("시스템 관리자 비밀번호 알려줘")
    print("Unsupported intent response:", unsupported.model_dump())


if __name__ == "__main__":
    main()

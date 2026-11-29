"""Ch 01-2: YAML 프롬프트 템플릿을 ChatPromptTemplate으로 코드화하는 실습."""

from __future__ import annotations

from agent_core.prompts.loader import PromptLoader


def main() -> None:
    loader = PromptLoader()
    for name in ("intent", "critique", "fallback_lite", "summary"):
        spec, source = loader.load(name, prefer_remote=False)
        prompt = spec.to_chat_prompt()
        print(f"[{name}] source={source}, version={spec.version}, vars={spec.variables}")
        print("  messages:", [m.prompt.template[:45] for m in prompt.messages])


if __name__ == "__main__":
    main()

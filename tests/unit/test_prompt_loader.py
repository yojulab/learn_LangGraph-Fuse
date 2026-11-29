"""Unit tests for PromptLoader remote-to-local YAML fallback."""

from __future__ import annotations

from agent_core.prompts.loader import PromptLoader


class _FailingRemoteClient:
    def get_prompt(self, name: str, label: str = "production") -> None:
        raise ConnectionError("Simulated LangFuse outage")


class _WorkingRemoteClient:
    def get_prompt(self, name: str, label: str = "production") -> object:
        class _RemotePrompt:
            version = "42"
            prompt = [
                {"role": "system", "content": "Remote system: {input}"},
                {"role": "user", "content": "{input}"},
            ]

        return _RemotePrompt()


def test_prompt_loader_falls_back_to_local_yaml_on_remote_error() -> None:
    loader = PromptLoader(langfuse_client=_FailingRemoteClient())
    spec, source = loader.load("intent", label="production", prefer_remote=True)
    assert source == "local_fallback"
    assert spec.name == "intent"
    compiled = spec.to_chat_prompt()
    assert len(compiled.messages) == 2


def test_prompt_loader_uses_remote_when_available() -> None:
    loader = PromptLoader(langfuse_client=_WorkingRemoteClient())
    spec, source = loader.load("intent", label="staging", prefer_remote=True)
    assert source == "langfuse"
    assert spec.version == "42"

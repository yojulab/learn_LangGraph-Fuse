"""Polymorphic Any-AI Provider Interface (BaseAIProvider) for PayLaw-Guard (Ch.01 ~ Ch.10).

사용자는 `.env.local`의 `AI_PROVIDER`, `AI_API_KEY`, `AI_BASE_URL`, `LLM_MODEL`만 변경하면
사내 온프레미스 vLLM(민감 급여 데이터), Ollama, OpenAI, Anthropic, Gemini,
그리고 Langfuse v4 AI Gateway(Zero-Code)를 코드 0줄 수정으로 전환할 수 있습니다.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, TypeVar

import requests

import config

T = TypeVar("T")


def deterministic_embed(text: str, dim: int = config.EMBEDDING_DIMENSION) -> list[float]:
    """Generate a deterministic unit-normalized hash vector when live embedding APIs are offline."""
    vec = [0.0] * dim
    tokens = text.lower().split() or [text.lower()]
    for tok in tokens:
        digest = hashlib.sha256(tok.encode("utf-8")).digest()
        for idx in range(0, len(digest), 2):
            pos = int.from_bytes(digest[idx : idx + 2], "big") % dim
            vec[pos] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def _normalize_dim(vec: list[float], target_dim: int) -> list[float]:
    if len(vec) == target_dim:
        return vec
    if len(vec) > target_dim:
        return vec[:target_dim]
    return vec + [0.0] * (target_dim - len(vec))


def _synthesize_default_from_schema(schema: dict[str, Any]) -> Any:
    """Build a deterministic valid object from a Pydantic JSON schema for offline CI mode."""
    defs = schema.get("$defs", {})

    def _build(node: dict[str, Any], field_name: str = "") -> Any:
        if "$ref" in node:
            ref_name = node["$ref"].split("/")[-1]
            return _build(defs.get(ref_name, {}), field_name)
        if "anyOf" in node:
            non_null = [sub for sub in node["anyOf"] if sub.get("type") != "null"]
            return _build(non_null[0], field_name) if non_null else None
        if "enum" in node and node["enum"]:
            return node["enum"][0]
        if "default" in node:
            return node["default"]

        t = node.get("type")
        if t == "object" or "properties" in node:
            props = node.get("properties", {})
            return {k: _build(v, k) for k, v in props.items()}
        if t == "array":
            item_schema = node.get("items", {"type": "string"})
            if "citation" in field_name or "article" in field_name:
                return ["근로기준법 제56조", "(주)넥스트워크 취업규칙 제32조"]
            return [_build(item_schema, field_name)]
        if t == "integer":
            return 0
        if t == "number":
            return 1.0
        if t == "boolean":
            return True
        if "disclaimer" in field_name:
            return "본 안내는 사내 규정 및 현행 근로기준법에 기반한 참고용이며, 최종 법적 판단은 노무사/인사팀 검토가 필요합니다."
        if "citation" in field_name or "law" in field_name:
            return "근로기준법 제56조(연장·야간 및 휴일 근로)"
        return f"offline_{field_name or 'text'}"

    return _build(schema)


class BaseAIProvider(ABC):
    """Abstract base interface across vLLM, Ollama, OpenAI, Claude, Gemini, and Langfuse Gateway."""

    provider_name: str = "base"

    def __init__(
        self,
        model: str,
        api_key: str = "",
        base_url: str = "",
        embedding_model: str = "",
        embedding_dim: int = config.EMBEDDING_DIMENSION,
        fallback_offline: bool = config.AI_FALLBACK_OFFLINE,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        self.model = model
        self.api_key = api_key
        self.base_url = base_url
        self.embedding_model = embedding_model or config.EMBEDDING_MODEL
        self.embedding_dim = embedding_dim
        self.fallback_offline = fallback_offline
        self.extra_headers: dict[str, str] = dict(extra_headers or {})
        self.last_response_headers: dict[str, str] = {}

    @abstractmethod
    def chat(self, messages: list[dict[str, str]], temperature: float = 0.0, **kwargs: Any) -> str:
        """Send chat messages and return assistant text content."""

    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        """Generate embedding vectors for a batch of texts."""

    def embed_query(self, text: str) -> list[float]:
        return self.embed([text])[0]

    def ask(
        self,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.0,
        headers: dict[str, str] | None = None,
    ) -> str:
        """Convenience wrapper for single-turn prompts with optional per-call headers."""
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        return self.chat(messages, temperature=temperature, extra_headers=headers)

    def chat_structured(self, prompt: str, response_model: type[T], temperature: float = 0.0) -> T:
        """Request JSON matching a Pydantic model and validate parsed output."""
        schema_dict: dict[str, Any] = {}
        if hasattr(response_model, "model_json_schema"):
            schema_dict = response_model.model_json_schema()  # type: ignore[attr-defined]
        schema_hint = json.dumps(schema_dict, ensure_ascii=False)

        if self.provider_name == "offline":
            synth = _synthesize_default_from_schema(schema_dict)
            return response_model.model_validate(synth)  # type: ignore[attr-defined]

        raw = self.ask(
            f"{prompt}\n\n반드시 아래 JSON 스키마만 유효한 JSON 객체로 반환하세요:\n{schema_hint}",
            temperature=temperature,
        )
        cleaned = raw.strip()
        if cleaned.startswith("[Offline"):
            synth = _synthesize_default_from_schema(schema_dict)
            return response_model.model_validate(synth)  # type: ignore[attr-defined]
        if "```" in cleaned:
            cleaned = cleaned.split("```")[1]
            if cleaned.startswith("json"):
                cleaned = cleaned[4:]
            cleaned = cleaned.strip()
        return response_model.model_validate_json(cleaned)  # type: ignore[attr-defined]

    def as_openai_client(self) -> _ProviderOpenAIAdapter:
        """Expose an OpenAI-SDK-compatible `.chat.completions.create` adapter."""
        return _ProviderOpenAIAdapter(self)


class OpenAICompatibleProvider(BaseAIProvider):
    """Provider for vLLM (on-prem payroll), Ollama, OpenAI, and Langfuse v4 AI Gateway."""

    provider_name = "openai_compatible"

    def __init__(self, *args: Any, provider_label: str = "openai_compatible", **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.provider_name = provider_label
        if not self.base_url:
            if provider_label == "vllm":
                self.base_url = config.VLLM_PAYROLL_BASE_URL
            elif provider_label == "ollama":
                self.base_url = "http://localhost:11434/v1"
            elif provider_label == "gateway":
                self.base_url = config.LANGFUSE_AI_GATEWAY_URL
            else:
                self.base_url = "https://api.openai.com/v1"

    def _headers(self, call_headers: dict[str, str] | None = None) -> dict[str, str]:
        headers = {"Content-Type": "application/json", **self.extra_headers}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        if call_headers:
            headers.update(call_headers)
        return headers

    def chat(self, messages: list[dict[str, str]], temperature: float = 0.0, **kwargs: Any) -> str:
        call_headers = kwargs.pop("extra_headers", None)
        url = f"{self.base_url.rstrip('/')}/chat/completions"
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            **kwargs,
        }
        try:
            resp = requests.post(url, headers=self._headers(call_headers), json=payload, timeout=15)
            resp.raise_for_status()
            self.last_response_headers = {k.lower(): v for k, v in resp.headers.items()}
            data = resp.json()
            return data["choices"][0]["message"]["content"]
        except Exception as exc:
            if self.fallback_offline:
                self.last_response_headers = {
                    "langfuse-trace-id": f"lf-offline-{uuid.uuid4().hex[:16]}",
                    "langfuse-observation-id": f"obs-{uuid.uuid4().hex[:12]}",
                }
                last_msg = messages[-1].get("content", "")[:140] if messages else ""
                return f"[OfflineFallback:{self.provider_name}:{self.model}] {last_msg} ({type(exc).__name__})"
            raise

    def embed(self, texts: list[str]) -> list[list[float]]:
        url = f"{self.base_url.rstrip('/')}/embeddings"
        payload = {"model": self.embedding_model, "input": texts}
        try:
            resp = requests.post(url, headers=self._headers(), json=payload, timeout=15)
            resp.raise_for_status()
            items = resp.json()["data"]
            return [_normalize_dim(item["embedding"], self.embedding_dim) for item in items]
        except Exception:
            if self.fallback_offline:
                return [deterministic_embed(t, self.embedding_dim) for t in texts]
            raise


class AnthropicProvider(BaseAIProvider):
    """Provider for Anthropic Claude Messages API (high-accuracy legal interpretation)."""

    provider_name = "anthropic"

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if not self.base_url or "8001" in self.base_url or "11434" in self.base_url:
            self.base_url = "https://api.anthropic.com/v1"

    def chat(self, messages: list[dict[str, str]], temperature: float = 0.0, **kwargs: Any) -> str:
        kwargs.pop("extra_headers", None)
        system_parts = [m["content"] for m in messages if m.get("role") == "system"]
        user_msgs = [m for m in messages if m.get("role") != "system"]
        url = f"{self.base_url.rstrip('/')}/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            **self.extra_headers,
        }
        payload: dict[str, Any] = {
            "model": self.model,
            "max_tokens": kwargs.get("max_tokens", 1024),
            "temperature": temperature,
            "messages": user_msgs,
        }
        if system_parts:
            payload["system"] = "\n".join(system_parts)
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=15)
            resp.raise_for_status()
            self.last_response_headers = {k.lower(): v for k, v in resp.headers.items()}
            blocks = resp.json().get("content", [])
            return "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
        except Exception as exc:
            if self.fallback_offline:
                last_msg = user_msgs[-1].get("content", "")[:140] if user_msgs else ""
                return f"[OfflineFallback:anthropic:{self.model}] {last_msg} ({type(exc).__name__})"
            raise

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [deterministic_embed(t, self.embedding_dim) for t in texts]


class GeminiProvider(BaseAIProvider):
    """Provider for Google Gemini REST API."""

    provider_name = "gemini"

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if not self.base_url or "8001" in self.base_url or "11434" in self.base_url:
            self.base_url = "https://generativelanguage.googleapis.com/v1beta"

    def chat(self, messages: list[dict[str, str]], temperature: float = 0.0, **kwargs: Any) -> str:
        kwargs.pop("extra_headers", None)
        url = f"{self.base_url.rstrip('/')}/models/{self.model}:generateContent?key={self.api_key}"
        contents = [
            {
                "role": "model" if m.get("role") == "assistant" else "user",
                "parts": [{"text": m.get("content", "")}],
            }
            for m in messages
        ]
        payload = {"contents": contents, "generationConfig": {"temperature": temperature}}
        try:
            resp = requests.post(url, json=payload, timeout=15)
            resp.raise_for_status()
            cands = resp.json().get("candidates", [])
            parts = cands[0]["content"]["parts"] if cands else []
            return "".join(p.get("text", "") for p in parts)
        except Exception as exc:
            if self.fallback_offline:
                last_msg = messages[-1].get("content", "")[:140] if messages else ""
                return f"[OfflineFallback:gemini:{self.model}] {last_msg} ({type(exc).__name__})"
            raise

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [deterministic_embed(t, self.embedding_dim) for t in texts]


class OfflineFallbackProvider(BaseAIProvider):
    """Deterministic zero-network provider for classroom labs and CI/CD regression gates."""

    provider_name = "offline"

    def chat(self, messages: list[dict[str, str]], temperature: float = 0.0, **kwargs: Any) -> str:
        self.last_response_headers = {
            "langfuse-trace-id": f"lf-trace-{uuid.uuid4().hex[:16]}",
            "langfuse-observation-id": f"lf-obs-{uuid.uuid4().hex[:12]}",
        }
        last = messages[-1].get("content", "") if messages else ""
        return (
            f"[PayLaw-Offline:{self.model}] {last[:180]} "
            "| 근거: 근로기준법 제56조·제60조 및 (주)넥스트워크 취업규칙 준수 (참고용 안내이며 최종 판단은 노무사 검토 필요)"
        )

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [deterministic_embed(t, self.embedding_dim) for t in texts]


@dataclass
class _AdapterMsg:
    content: str


@dataclass
class _AdapterChoice:
    message: _AdapterMsg


@dataclass
class _AdapterChatResp:
    choices: list[_AdapterChoice]


@dataclass
class _AdapterEmbedItem:
    embedding: list[float]


@dataclass
class _AdapterEmbedResp:
    data: list[_AdapterEmbedItem]


class _ProviderOpenAIAdapter:
    """Thin adapter exposing `.chat.completions.create` and `.embeddings.create`."""

    def __init__(self, provider: BaseAIProvider) -> None:
        self._provider = provider
        self.chat = self._ChatNamespace(provider)
        self.embeddings = self._EmbeddingsNamespace(provider)

    class _ChatNamespace:
        def __init__(self, provider: BaseAIProvider) -> None:
            self.completions = self._Completions(provider)

        class _Completions:
            def __init__(self, provider: BaseAIProvider) -> None:
                self._provider = provider

            def create(
                self,
                model: str | None = None,
                messages: list[dict[str, str]] | None = None,
                temperature: float = 0.0,
                **kwargs: Any,
            ) -> _AdapterChatResp:
                text = self._provider.chat(messages or [], temperature=temperature, **kwargs)
                return _AdapterChatResp(choices=[_AdapterChoice(message=_AdapterMsg(content=text))])

    class _EmbeddingsNamespace:
        def __init__(self, provider: BaseAIProvider) -> None:
            self._provider = provider

        def create(self, model: str | None = None, input: list[str] | str = "") -> _AdapterEmbedResp:
            texts = [input] if isinstance(input, str) else list(input)
            vecs = self._provider.embed(texts)
            return _AdapterEmbedResp(data=[_AdapterEmbedItem(embedding=v) for v in vecs])


PROVIDER_REGISTRY: dict[str, type[BaseAIProvider]] = {
    "vllm": OpenAICompatibleProvider,
    "ollama": OpenAICompatibleProvider,
    "openai": OpenAICompatibleProvider,
    "gateway": OpenAICompatibleProvider,
    "openai_compatible": OpenAICompatibleProvider,
    "anthropic": AnthropicProvider,
    "gemini": GeminiProvider,
    "offline": OfflineFallbackProvider,
}


def get_ai_provider(
    provider: str | None = None,
    model: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
    embedding_model: str | None = None,
    extra_headers: dict[str, str] | None = None,
) -> BaseAIProvider:
    """Instantiate a BaseAIProvider subclass from arguments or `.env.local` settings."""
    name = (provider or os.getenv("AI_PROVIDER") or config.AI_PROVIDER).strip().lower()
    cls = PROVIDER_REGISTRY.get(name, OpenAICompatibleProvider)

    resolved_model = model or os.getenv("LLM_MODEL") or config.LLM_MODEL
    resolved_emb_model = embedding_model or os.getenv("EMBEDDING_MODEL") or config.EMBEDDING_MODEL
    resolved_key = api_key or os.getenv("AI_API_KEY") or config.AI_API_KEY
    resolved_url = base_url or os.getenv("AI_BASE_URL") or config.AI_BASE_URL

    if cls is OpenAICompatibleProvider:
        if name == "openai" and (not base_url) and ("8001" in resolved_url or "11434" in resolved_url):
            resolved_url = "https://api.openai.com/v1"
        elif name == "gateway" and not base_url:
            resolved_url = config.LANGFUSE_AI_GATEWAY_URL
        return OpenAICompatibleProvider(
            model=resolved_model,
            api_key=resolved_key,
            base_url=resolved_url,
            embedding_model=resolved_emb_model,
            provider_label=name,
            extra_headers=extra_headers,
        )
    return cls(
        model=resolved_model,
        api_key=resolved_key,
        base_url=resolved_url,
        embedding_model=resolved_emb_model,
        extra_headers=extra_headers,
    )


def get_embedding_provider(
    provider: str | None = None,
    embedding_model: str | None = None,
    api_key: str | None = None,
    base_url: str | None = None,
) -> BaseAIProvider:
    """Instantiate a BaseAIProvider configured specifically for embeddings."""
    return get_ai_provider(
        provider=provider or os.getenv("EMBEDDING_PROVIDER") or config.EMBEDDING_PROVIDER,
        api_key=api_key or os.getenv("EMBEDDING_API_KEY") or config.EMBEDDING_API_KEY,
        base_url=base_url or os.getenv("EMBEDDING_BASE_URL") or config.EMBEDDING_BASE_URL,
        embedding_model=embedding_model or os.getenv("EMBEDDING_MODEL") or config.EMBEDDING_MODEL,
    )

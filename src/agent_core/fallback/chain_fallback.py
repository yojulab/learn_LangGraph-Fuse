"""3-Tier AI Fallback Chain: Primary -> Degraded AI -> Deterministic Rule."""

from __future__ import annotations

from typing import Any

from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import Runnable, RunnableLambda
from pydantic import BaseModel

from agent_core.prompts.loader import PromptLoader
from agent_core.skills.fallback_rules import deterministic_fallback_skill


class FallbackOutcome(BaseModel):
    """Result envelope recording which fallback tier served the request."""

    answer: str
    tier: str  # level_1_primary | level_2_degraded_ai | level_3_deterministic
    intent: str
    error_trace: list[str] = []


class ThreeTierFallbackRunner:
    """Execute a request across 3 resilience tiers with observability metadata."""

    def __init__(
        self,
        primary_llm: Runnable[Any, Any],
        degraded_llm: Runnable[Any, Any] | None = None,
        prompt_loader: PromptLoader | None = None,
    ) -> None:
        self.primary_llm = primary_llm
        self.degraded_llm = degraded_llm or primary_llm
        self.prompt_loader = prompt_loader or PromptLoader()

    def build_lcel_fallback_chain(self, prompt_name: str = "summary") -> Runnable[Any, str]:
        """Build a LangChain Runnable using `.with_fallbacks()` across Level 1 & Level 2."""
        primary_spec, _ = self.prompt_loader.load(prompt_name, prefer_remote=False)
        lite_spec, _ = self.prompt_loader.load("fallback_lite", prefer_remote=False)

        primary_chain = primary_spec.to_chat_prompt() | self.primary_llm | StrOutputParser()
        degraded_chain = (
            RunnableLambda(lambda x: {"input": x.get("query", str(x))})
            | lite_spec.to_chat_prompt()
            | self.degraded_llm
            | StrOutputParser()
        )
        return primary_chain.with_fallbacks([degraded_chain])

    def invoke(
        self,
        user_input: str,
        intent: str = "general",
        context: dict[str, Any] | None = None,
    ) -> FallbackOutcome:
        """Run Level 1 -> Level 2 -> Level 3 fallback explicitly with tier tracking."""
        errors: list[str] = []
        payload = context or {"query": user_input, "agent_outputs": user_input}

        if intent == "intent_unsupported":
            rule_result = deterministic_fallback_skill(intent, user_input)
            return FallbackOutcome(
                answer=rule_result.data["message"],
                tier="level_3_deterministic",
                intent=intent,
                error_trace=["intent_unsupported_routed_to_level_3"],
            )

        # Level 1: Primary
        try:
            primary_spec, _ = self.prompt_loader.load("summary", prefer_remote=False)
            chain_l1 = primary_spec.to_chat_prompt() | self.primary_llm | StrOutputParser()
            answer = chain_l1.invoke(payload)
            return FallbackOutcome(
                answer=str(answer),
                tier="level_1_primary",
                intent=intent,
                error_trace=errors,
            )
        except Exception as exc:
            errors.append(f"L1_error: {exc}")

        # Level 2: Degraded AI
        try:
            lite_spec, _ = self.prompt_loader.load("fallback_lite", prefer_remote=False)
            chain_l2 = lite_spec.to_chat_prompt() | self.degraded_llm | StrOutputParser()
            answer = chain_l2.invoke({"input": user_input})
            return FallbackOutcome(
                answer=str(answer),
                tier="level_2_degraded_ai",
                intent=intent,
                error_trace=errors,
            )
        except Exception as exc:
            errors.append(f"L2_error: {exc}")

        # Level 3: Deterministic Rule Fallback
        rule_result = deterministic_fallback_skill(intent, user_input)
        return FallbackOutcome(
            answer=rule_result.data["message"],
            tier="level_3_deterministic",
            intent=intent,
            error_trace=errors,
        )

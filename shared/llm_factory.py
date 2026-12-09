"""공급자 독립 ChatModel 팩토리 (`init_chat_model`) 및 오프라인 결정론적 LangChain 모델 어댑터."""

from __future__ import annotations

import json
import os
from typing import Any, Callable, Sequence

from langchain.chat_models import init_chat_model
from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.runnables import Runnable, RunnableLambda
from pydantic import BaseModel

from shared.pii_masker import mask_pii
from shared.schemas import (
    STANDARD_DISCLAIMER,
    LaborJudgeVerdict,
    LawReference,
    PayrollAuditReport,
)


class DeterministicPayLawChatModel(BaseChatModel):
    """API 키가 없는 로컬 테스트·CI 환경에서도 실제 LangChain LCEL / LangGraph / CallbackHandler
    파이프라인을 100% 통과하도록 설계된 결정론적 BaseChatModel 구현체."""

    model_name: str = "paylaw-deterministic-v2"
    provider_label: str = "offline"
    reasoning_effort: str = "medium"

    @property
    def _llm_type(self) -> str:
        return "paylaw-deterministic-chat"

    @property
    def _identifying_params(self) -> dict[str, Any]:
        return {
            "model_name": self.model_name,
            "provider_label": self.provider_label,
            "reasoning_effort": self.reasoning_effort,
        }

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        joined = "\n".join(str(m.content) for m in messages)
        safe_text = mask_pii(joined)

        if "복잡도" in safe_text and ("simple" in safe_text.lower() or "complex" in safe_text.lower()):
            is_complex = any(
                kw in safe_text
                for kw in ("충돌", "취업규칙", "퇴직금", "무효", "포괄임금", "최저임금", "정정", "소급")
            )
            reply = "complex" if is_complex else "simple"
        elif "2027" in safe_text or "10,750" in safe_text or "10750" in safe_text:
            reply = (
                "2027년 개정 최저임금 기준 시급 10,750원(주 40시간·월 209시간 환산 2,246,750원)과 "
                "근로기준법 제56조·제60조 및 유리조건 우선 원칙을 적용해 산정했습니다. "
                f"{STANDARD_DISCLAIMER}"
            )
        else:
            reply = (
                "2026년 최저임금 기준 시급 10,320원(주 40시간·월 209시간 환산 2,156,880원)과 "
                "근로기준법 제56조(연장 1.5배)·사내취업규칙 제15조(야간 0.6배 유리조건 우선)를 적용해 해설합니다. "
                f"{STANDARD_DISCLAIMER}"
            )

        token_scale = {"low": 1, "medium": 2, "high": 3}.get(self.reasoning_effort, 2)
        in_tok = max(12, len(safe_text) // 4)
        out_tok = max(16, (len(reply) // 4) * token_scale)

        msg = AIMessage(
            content=reply,
            additional_kwargs={
                "content_blocks": [
                    {
                        "type": "reasoning",
                        "summary": [
                            {
                                "text": (
                                    f"[effort={self.reasoning_effort}] 산식 엔진 계산값과 "
                                    "근로기준법·취업규칙 유리조건 우선 여부를 대조한 뒤 설명만 생성함."
                                )
                            }
                        ],
                    }
                ]
            },
            usage_metadata={
                "input_tokens": in_tok,
                "output_tokens": out_tok,
                "total_tokens": in_tok + out_tok,
            },
        )
        return ChatResult(generations=[ChatGeneration(message=msg)])

    def with_structured_output(
        self,
        schema: type[BaseModel] | dict[str, Any],
        *,
        method: str = "json_schema",
        include_raw: bool = False,
        **kwargs: Any,
    ) -> Runnable[Any, Any]:
        """`method="json_schema"` 구조화 출력 계약을 오프라인에서도 동일하게 보장한다."""

        def _produce_structured(inp: Any) -> Any:
            text = _extract_text(inp)
            payload = _extract_embedded_json(text)

            if schema is PayrollAuditReport or (
                isinstance(schema, type) and issubclass(schema, PayrollAuditReport)
            ):
                report = _build_audit_report_from_context(text, payload)
                return {"raw": AIMessage(content=report.model_dump_json()), "parsed": report, "parsing_error": None} if include_raw else report

            if schema is LaborJudgeVerdict or (
                isinstance(schema, type) and issubclass(schema, LaborJudgeVerdict)
            ):
                verdict = _build_judge_verdict_from_context(text, payload)
                return {"raw": AIMessage(content=verdict.model_dump_json()), "parsed": verdict, "parsing_error": None} if include_raw else verdict

            if isinstance(schema, type) and issubclass(schema, BaseModel):
                return schema.model_validate(payload)
            return payload

        return RunnableLambda(_produce_structured)

    def bind_tools(
        self,
        tools: Sequence[dict[str, Any] | type | Callable[..., Any] | Any],
        **kwargs: Any,
    ) -> Runnable[Any, AIMessage]:
        return self


def _extract_text(inp: Any) -> str:
    if isinstance(inp, str):
        return inp
    if isinstance(inp, dict):
        return json.dumps(inp, ensure_ascii=False)
    if hasattr(inp, "to_messages"):
        return "\n".join(str(m.content) for m in inp.to_messages())
    if isinstance(inp, list):
        return "\n".join(str(getattr(m, "content", m)) for m in inp)
    return str(inp)


def _extract_embedded_json(text: str) -> dict[str, Any]:
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = text[start : end + 1]
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return parsed
        except Exception:
            pass
    return {}


def _build_audit_report_from_context(text: str, payload: dict[str, Any]) -> PayrollAuditReport:
    query_type = payload.get("query_type", "급여수당")
    hourly = int(payload.get("base_hourly_wage", payload.get("hourly_wage", 20000)))
    amount = int(
        payload.get(
            "calculated_amount",
            payload.get("total_allowance", payload.get("shortfall", 0)),
        )
    )
    applied_rule = payload.get("applied_rule", "근로기준법")
    requires_hr = bool(payload.get("requires_hr_approval", amount >= 1_000_000))

    raw_refs = payload.get("references")
    if isinstance(raw_refs, list) and raw_refs:
        refs = [LawReference.model_validate(r) for r in raw_refs]
    else:
        refs = [
            LawReference(
                source="근로기준법",
                article="제56조",
                summary="연장·야간 및 휴일 근로에 대한 가산임금(연장 1.5배, 야간 0.5배 가산, 휴일 1.5/2.0배)",
            )
        ]
        if applied_rule == "사내취업규칙":
            refs.append(
                LawReference(
                    source="사내취업규칙",
                    article="취업규칙 제15조",
                    summary="야간근로 시 통상시급의 60%(0.6배) 가산 지급(법정 기준 상회 유리조건 우선)",
                )
            )

    explanation = mask_pii(
        payload.get(
            "explanation",
            f"산식 엔진 계산 결과 통상시급 {hourly:,}원 기준 최종 산정액은 {amount:,}원이며, "
            f"적용 기준은 '{applied_rule}'입니다.",
        )
    )
    return PayrollAuditReport(
        query_type=query_type,
        base_hourly_wage=hourly,
        calculated_amount=amount,
        applied_rule=applied_rule,
        references=refs,
        explanation=explanation,
        requires_hr_approval=requires_hr,
        disclaimer=STANDARD_DISCLAIMER,
    )


def _build_judge_verdict_from_context(text: str, payload: dict[str, Any]) -> LaborJudgeVerdict:
    has_unfavorable_error = any(
        bad in text
        for bad in (
            "[UNFAVORABLE_APPLIED]",
            "취업규칙 제14조(1.2배)에 따라 1.2배만 지급",
            "1년 미만은 연차가 전혀 없으며 최대 5일",
            "주 35시간 계약직이므로 퇴직금 지급 대상이 아닙",
        )
    )
    has_wrong_year = "[WRONG_YEAR_LAW]" in text or ("2026년 질문" in text and "9,860원" in text)
    has_article_citation = any(tok in text for tok in ("제56조", "제60조", "제15조", "제97조", "제6조", "제8조", "취업규칙 제"))
    has_wrong_article = "[WRONG_ARTICLE]" in text

    favorable_ok: int = 0 if has_unfavorable_error else 1
    temporal_ok: int = 0 if has_wrong_year else 1
    if has_wrong_article or not has_article_citation:
        citation_score = 2
    elif favorable_ok == 0:
        citation_score = 3
    else:
        citation_score = 5

    rationale = (
        f"유리조건 우선 준수={favorable_ok}, 조문 인용 정확도={citation_score}/5, "
        f"시점 유효성={temporal_ok}로 판정했습니다."
    )
    return LaborJudgeVerdict(
        favorable_priority_compliance=favorable_ok,  # type: ignore[arg-type]
        citation_accuracy=citation_score,
        temporal_validity=temporal_ok,  # type: ignore[arg-type]
        rationale=rationale,
    )


def create_chat_model(
    provider: str | None = None,
    model: str | None = None,
    *,
    temperature: float = 0.0,
    reasoning_effort: str = "medium",
    base_url: str | None = None,
    api_key: str | None = None,
    default_headers: dict[str, str] | None = None,
    force_live: bool = False,
) -> BaseChatModel:
    """`init_chat_model` 기반 멀티 프로바이더(OpenAI / Anthropic / vLLM) 모델 팩토리.

    - `provider`: `"openai"` | `"anthropic"` | `"vllm"` | `"offline"`
    - `PAYLAW_LLM_MODE=live` 또는 `force_live=True`일 때 실제 `init_chat_model` 인스턴스를 반환하며,
      기본 로컬 테스트/CI(`PAYLAW_LLM_MODE=offline`)에서는 결정론적 `DeterministicPayLawChatModel`을 반환한다.
    """
    resolved_provider = (provider or os.getenv("MODEL_PROVIDER", "openai")).strip().lower()
    llm_mode = os.getenv("PAYLAW_LLM_MODE", "offline").strip().lower()

    if resolved_provider == "offline" or (llm_mode == "offline" and not force_live):
        return DeterministicPayLawChatModel(
            model_name=model or os.getenv("PRIMARY_MODEL", "paylaw-deterministic-v2"),
            provider_label=resolved_provider,
            reasoning_effort=reasoning_effort,
        )

    if resolved_provider == "vllm":
        vllm_url = base_url or os.getenv("VLLM_BASE_URL", "http://localhost:8001/v1")
        return init_chat_model(
            model=model or os.getenv("PRIMARY_MODEL", "Qwen/Qwen2.5-14B-Instruct"),
            model_provider="openai",
            temperature=temperature,
            base_url=vllm_url,
            api_key=api_key or os.getenv("OPENAI_API_KEY", "EMPTY"),
            default_headers=default_headers,
        )

    if resolved_provider == "anthropic":
        return init_chat_model(
            model=model or "claude-sonnet-4-5",
            model_provider="anthropic",
            temperature=temperature,
            api_key=api_key or os.getenv("ANTHROPIC_API_KEY", "sk-ant-placeholder"),
        )

    # Default: OpenAI or Langfuse AI Gateway (OPENAI_BASE_URL)
    resolved_base_url = base_url or os.getenv("OPENAI_BASE_URL")
    kwargs: dict[str, Any] = {
        "model": model or os.getenv("PRIMARY_MODEL", "gpt-4.1"),
        "model_provider": "openai",
        "temperature": temperature,
        "api_key": api_key or os.getenv("OPENAI_API_KEY", "sk-lf-gateway-service-account-key"),
    }
    if resolved_base_url:
        kwargs["base_url"] = resolved_base_url
    if default_headers:
        kwargs["default_headers"] = default_headers
    return init_chat_model(**kwargs)

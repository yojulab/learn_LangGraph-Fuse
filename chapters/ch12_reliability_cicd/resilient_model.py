"""Ch.12 Tenacity 스마트 재시도 & LangChain `.with_retry()` + `.with_fallbacks()` (`resilient_model.py`).

핵심 신뢰성 규칙 (도서 15.1-2절 & 15.2절):
1. 일시적 오류(429 `RateLimitError`, 5xx `InternalServerError` / `APIError`, 네트워크 타임아웃)만 지수 백오프 + Jitter로 최대 3회 재시도하고 실패 시 대체 모델(Fallback)로 전환한다.
2. 영구적 클라이언트 오류(400 `BadRequestError`, 401 `AuthenticationError`, 403 `PermissionDeniedError`, 404 `NotFoundError`)는 절대 재시도하거나 폴백으로 비용을 낭비하지 않고 즉시 예외를 발생시킨다.
"""

from __future__ import annotations

from typing import Any, Callable

import httpx
from langchain_core.runnables import Runnable, RunnableLambda
from openai import (
    APIConnectionError,
    APIError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    InternalServerError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitError,
)
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_random_exponential

from shared.llm_factory import create_chat_model

NON_RETRYABLE_4XX = (
    BadRequestError,
    AuthenticationError,
    PermissionDeniedError,
    NotFoundError,
)


def is_transient_llm_exception(exc: BaseException) -> bool:
    """400/401/403/404 영구 오류는 제외하고 429/5xx/네트워크 오류만 재시도 대상으로 판정한다."""
    if isinstance(exc, NON_RETRYABLE_4XX):
        return False
    return isinstance(
        exc,
        (
            RateLimitError,
            InternalServerError,
            APIConnectionError,
            APITimeoutError,
            APIError,
            httpx.TimeoutException,
        ),
    )


def call_with_tenacity(
    fn: Callable[[], Any],
    *,
    max_attempts: int = 3,
    min_wait: float = 0.02,
    max_wait: float = 0.25,
) -> Any:
    """1. Tenacity `stop_after_attempt(3)` + `wait_random_exponential`(Jitter) 재시도 실행기."""

    @retry(
        stop=stop_after_attempt(max_attempts),
        wait=wait_random_exponential(multiplier=min_wait, max=max_wait),
        retry=retry_if_exception(is_transient_llm_exception),
        reraise=True,
    )
    def _wrapped() -> Any:
        return fn()

    return _wrapped()


def build_resilient_runnable(
    primary_fn: Callable[[Any], Any] | None = None,
    fallback_fn: Callable[[Any], Any] | None = None,
    *,
    max_attempts: int = 3,
) -> Runnable[Any, Any]:
    """2. LangChain `.with_retry()` + `.with_fallbacks(exceptions_to_handle=(RateLimitError, APIError))` 체인.

    OpenAI SDK에서 `BadRequestError`(400)와 `AuthenticationError`(401)는 `APIError`의 서브클래스이므로,
    1차 재시도 대상은 `(RateLimitError, InternalServerError, APIConnectionError, APITimeoutError)`로 엄격히 제한하고
    400/401 발생 시에는 폴백 모델로도 넘어가지 않도록 가드하여 토큰 낭비를 차단한다.
    """
    default_primary_llm = create_chat_model(provider="openai", reasoning_effort="high")
    default_fallback_llm = create_chat_model(provider="anthropic", reasoning_effort="medium")

    base_primary: Runnable[Any, Any] = (
        RunnableLambda(primary_fn)
        if primary_fn is not None
        else RunnableLambda(lambda q: str(default_primary_llm.invoke(q).content))
    )
    base_fallback: Runnable[Any, Any] = (
        RunnableLambda(fallback_fn)
        if fallback_fn is not None
        else RunnableLambda(lambda q: f"[Fallback Model 응답] {default_fallback_llm.invoke(q).content}")
    )

    last_error: dict[str, BaseException | None] = {"exc": None}

    def _tracked_primary(inp: Any) -> Any:
        try:
            return base_primary.invoke(inp)
        except BaseException as exc:
            last_error["exc"] = exc
            raise

    retried_primary = RunnableLambda(_tracked_primary).with_retry(
        retry_if_exception_type=(
            RateLimitError,
            InternalServerError,
            APIConnectionError,
            APITimeoutError,
        ),
        wait_exponential_jitter=True,
        stop_after_attempt=max_attempts,
    )

    def _safe_fallback_guard(inp: Any) -> Any:
        err = last_error["exc"]
        if isinstance(err, NON_RETRYABLE_4XX):
            raise err
        return base_fallback.invoke(inp)

    guarded_fallback = RunnableLambda(_safe_fallback_guard)
    return retried_primary.with_fallbacks(
        fallbacks=[guarded_fallback],
        exceptions_to_handle=(RateLimitError, APIError),
    )


def make_simulated_openai_error(status_code: int, message: str = "Simulated API failure") -> Exception:
    """테스트 및 카오스 엔지니어링 실습을 위해 표준 OpenAI HTTP 상태 예외 객체를 생성한다."""
    req = httpx.Request("POST", "http://localhost:8080/openai/v1/chat/completions")
    resp = httpx.Response(status_code=status_code, request=req, json={"error": {"message": message}})
    body = {"error": {"message": message}}
    if status_code == 400:
        return BadRequestError(message=message, response=resp, body=body)
    if status_code == 401:
        return AuthenticationError(message=message, response=resp, body=body)
    if status_code == 429:
        return RateLimitError(message=message, response=resp, body=body)
    return InternalServerError(message=message, response=resp, body=body)

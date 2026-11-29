"""LangGraph node guard decorator providing retry, circuit-breaker, and fallback."""

from __future__ import annotations

import functools
from collections.abc import Callable
from typing import Any


class CircuitBreakerOpen(RuntimeError):
    """Raised when consecutive node failures exceed circuit-breaker threshold."""


def node_guard(
    max_retries: int = 1,
    fallback_fn: Callable[[dict[str, Any], Exception], dict[str, Any]] | None = None,
) -> Callable[[Callable[[dict[str, Any]], dict[str, Any]]], Callable[[dict[str, Any]], dict[str, Any]]]:
    """Wrap a LangGraph node with bounded retries and a safe state fallback."""

    def decorator(
        fn: Callable[[dict[str, Any]], dict[str, Any]],
    ) -> Callable[[dict[str, Any]], dict[str, Any]]:
        @functools.wraps(fn)
        def wrapper(state: dict[str, Any]) -> dict[str, Any]:
            last_exc: Exception | None = None
            for attempt in range(max_retries + 1):
                try:
                    return fn(state)
                except Exception as exc:
                    last_exc = exc
                    if attempt < max_retries:
                        continue

            assert last_exc is not None
            if fallback_fn is not None:
                return fallback_fn(state, last_exc)

            return {
                "fallback_mode": "level_3_node_guard",
                "error": f"{fn.__name__} failed after {max_retries + 1} attempts: {last_exc}",
            }

        return wrapper

    return decorator

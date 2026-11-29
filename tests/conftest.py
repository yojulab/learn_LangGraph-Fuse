"""Shared pytest fixtures for unit and integration tests."""

from __future__ import annotations

import pytest
from langchain_core.runnables import RunnableLambda


@pytest.fixture
def mock_ok_llm() -> RunnableLambda:
    """Deterministic runnable returning a valid string response."""
    return RunnableLambda(lambda _: "정상 응답: 제주도 해산물과 소비뇽 블랑 페어링을 추천합니다.")


@pytest.fixture
def mock_failing_llm() -> RunnableLambda:
    """Runnable raising an API failure to test fallback transitions."""

    def _fail(_: object) -> str:
        raise RuntimeError("Simulated LLM API 503")

    return RunnableLambda(_fail)

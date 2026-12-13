"""Ch.04 완료 기준 테스트: Zero-Code(Langfuse SDK 미임포트), 8 KiB 메타데이터 가드, FULL 모드 적재 검증."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from chapters.ch04_langfuse_gateway.gateway_client import (
    MAX_LANGFUSE_METADATA_BYTES,
    _build_inprocess_gateway_http_client,
    build_gateway_headers,
    invoke_paylaw_gateway,
)
from dockers.gateway_service import _RECENT_TRACES


def test_ch04_gateway_client_does_not_import_langfuse_sdk() -> None:
    src_path = Path(__file__).resolve().parent / "gateway_client.py"
    tree = ast.parse(src_path.read_text(encoding="utf-8"))

    imported_modules: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_modules.append(node.module)

    assert not any(mod == "langfuse" or mod.startswith("langfuse.") for mod in imported_modules)


def test_ch04_metadata_8kib_guard() -> None:
    ok_headers = build_gateway_headers(
        environment="staging",
        tags=["hr", "payroll"],
        metadata={"dept": "dev", "pad": "a" * 200},
        session_id="sess-001",
    )
    assert ok_headers["langfuse-environment"] == "staging"
    assert ok_headers["langfuse-tags"] == "hr,payroll"
    assert ok_headers["langfuse-session-id"] == "sess-001"
    assert len(ok_headers["langfuse-metadata"].encode("utf-8")) <= MAX_LANGFUSE_METADATA_BYTES

    oversized = {"blob": "가" * 4000}  # UTF-8 12,000 bytes > 8,192 bytes
    with pytest.raises(ValueError, match="8 KiB"):
        build_gateway_headers(metadata=oversized)


def test_ch04_gateway_full_mode_ingestion_and_trace_headers() -> None:
    _RECENT_TRACES.clear()
    http_client = _build_inprocess_gateway_http_client()
    out = invoke_paylaw_gateway(
        "주민번호 920303-1234567 직원의 2026년 최저임금 기준을 알려주세요.",
        session_id="sess-ch04-test",
        environment="eval",
        tags=["ch04", "full-mode"],
        metadata={"chapter": 4, "team": "hr-ops"},
        http_client=http_client,
    )

    assert len(out["trace_id"]) == 32
    assert len(out["observation_id"]) == 16
    assert "920303-1234567" not in out["masked_question"]
    assert len(_RECENT_TRACES) == 1

    recorded = _RECENT_TRACES[-1]
    assert recorded["trace_id"] == out["trace_id"]
    assert recorded["environment"] == "eval"
    assert recorded["tags"] == ["ch04", "full-mode"]
    assert recorded["session_id"] == "sess-ch04-test"
    assert recorded["metadata"]["team"] == "hr-ops"
    # FULL 모드: 마스킹된 프롬프트 원문과 응답 원문이 모두 보존됨
    assert any("******-*******" in str(m.get("content", "")) for m in recorded["input"])
    assert "10,320원" in recorded["output"]

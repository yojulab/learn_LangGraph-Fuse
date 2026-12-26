"""Ch.04 Zero-Code Langfuse AI Gateway 연동 및 표준 헤더 주입 (`gateway_client.py`).

중요 원칙: 이 모듈은 Langfuse Python SDK를 전혀 import하지 않는다.
오직 표준 `openai.OpenAI` 클라이언트의 `base_url`과 `default_headers`만 주입하여
중앙 AI Gateway(`FULL` 모드)로 프롬프트·응답·메타데이터를 적재한다.
"""

from __future__ import annotations

import json
import os
from typing import Any

import httpx
from openai import OpenAI

import visualizer
from shared.pii_masker import mask_pii

MAX_LANGFUSE_METADATA_BYTES = 8 * 1024  # 8 KiB


def build_gateway_headers(
    *,
    environment: str | None = None,
    tags: list[str] | None = None,
    metadata: dict[str, Any] | None = None,
    session_id: str | None = None,
    traceparent: str | None = None,
) -> dict[str, str]:
    """Langfuse AI Gateway 표준 HTTP 헤더를 생성하고 `langfuse-metadata` 8 KiB 상한을 검증한다."""
    resolved_env = (environment or os.getenv("APP_ENV", "dev")).strip()
    headers: dict[str, str] = {
        "langfuse-environment": resolved_env,
    }
    if tags:
        clean_tags = [t.strip() for t in tags if t and t.strip()]
        if clean_tags:
            headers["langfuse-tags"] = ",".join(clean_tags)

    if session_id:
        headers["langfuse-session-id"] = session_id.strip()

    if metadata is not None:
        encoded = json.dumps(metadata, ensure_ascii=False, separators=(",", ":"))
        byte_len = len(encoded.encode("utf-8"))
        if byte_len > MAX_LANGFUSE_METADATA_BYTES:
            raise ValueError(
                f"langfuse-metadata exceeds 8 KiB limit: {byte_len} bytes > {MAX_LANGFUSE_METADATA_BYTES} bytes"
            )
        headers["langfuse-metadata"] = encoded

    if traceparent:
        headers["traceparent"] = traceparent.strip()

    return headers


def create_zero_code_openai_client(
    *,
    base_url: str | None = None,
    api_key: str | None = None,
    environment: str | None = None,
    tags: list[str] | None = None,
    metadata: dict[str, Any] | None = None,
    http_client: httpx.Client | None = None,
) -> OpenAI:
    """Langfuse SDK 의존성 없이 `base_url`과 `default_headers`만으로 관측성을 활성화한 OpenAI 클라이언트를 생성한다."""
    resolved_base = base_url or os.getenv("OPENAI_BASE_URL", "http://localhost:8080/openai/v1")
    resolved_key = api_key or os.getenv("OPENAI_API_KEY", "sk-lf-gateway-service-account-key")
    default_headers = build_gateway_headers(
        environment=environment,
        tags=tags,
        metadata=metadata,
    )
    return OpenAI(
        base_url=resolved_base,
        api_key=resolved_key,
        default_headers=default_headers,
        http_client=http_client,
    )


def invoke_paylaw_gateway(
    question: str,
    *,
    session_id: str,
    environment: str | None = None,
    tags: list[str] | None = None,
    metadata: dict[str, Any] | None = None,
    traceparent: str | None = None,
    model: str = "gpt-4.1-mini",
    base_url: str | None = None,
    http_client: httpx.Client | None = None,
) -> dict[str, Any]:
    """사전 PII 마스킹 후 AI Gateway를 호출하고 응답 본문과 `langfuse-trace-id` 헤더를 함께 반환한다."""
    masked_question = mask_pii(question)
    client = create_zero_code_openai_client(
        base_url=base_url,
        environment=environment,
        tags=tags,
        metadata=metadata,
        http_client=http_client,
    )
    extra_headers = build_gateway_headers(
        environment=environment,
        session_id=session_id,
        traceparent=traceparent,
    )

    raw_response = client.chat.completions.with_raw_response.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "당신은 (주)AXFoundly 급여·노동법 상담 에이전트입니다. 유리조건 우선 원칙을 준수하세요.",
            },
            {"role": "user", "content": masked_question},
        ],
        extra_headers=extra_headers,
    )
    parsed = raw_response.parse()
    content = parsed.choices[0].message.content or ""
    return {
        "answer": content,
        "masked_question": masked_question,
        "trace_id": raw_response.headers.get("langfuse-trace-id", ""),
        "observation_id": raw_response.headers.get("langfuse-observation-id", ""),
        "headers_sent": {**build_gateway_headers(environment=environment, tags=tags, metadata=metadata), **extra_headers},
    }


def _build_inprocess_gateway_http_client() -> httpx.Client:
    """로컬 게이트웨이 컨테이너 미기동 상태에서도 동일 FastAPI AI Gateway를 경유하도록 동기 브리지를 구성한다."""
    from fastapi.testclient import TestClient

    from dockers.gateway_service import app as gateway_app

    tc = TestClient(gateway_app)

    def _handler(request: httpx.Request) -> httpx.Response:
        resp = tc.request(
            method=request.method,
            url=request.url.raw_path.decode("ascii"),
            headers=dict(request.headers),
            content=request.content,
        )
        return httpx.Response(
            status_code=resp.status_code,
            headers=dict(resp.headers),
            content=resp.content,
        )

    return httpx.Client(transport=httpx.MockTransport(_handler))


def main() -> None:
    base_url = os.getenv("OPENAI_BASE_URL", "http://localhost:8080/openai/v1")
    http_client: httpx.Client | None = None
    try:
        httpx.get(base_url.replace("/openai/v1", "/health"), timeout=1.0).raise_for_status()
    except Exception:
        http_client = _build_inprocess_gateway_http_client()

    res = invoke_paylaw_gateway(
        "제 전화번호 010-5555-7777이고 2026년 최저임금과 야간수당 가산율이 궁금합니다.",
        session_id="sess-emp-101-ch04",
        environment="dev",
        tags=["paylaw-guard", "ch04-zero-code", "payroll"],
        metadata={"department": "platform", "employee_tier": "senior", "collection_mode": "FULL"},
        http_client=http_client,
    )
    visualizer.render_cli_table(
        "Ch.04 Zero-Code AI Gateway 호출 및 FULL 수집 헤더 검증",
        ["항목", "값"],
        [
            ["마스킹된 질문", res["masked_question"]],
            ["langfuse-trace-id", res["trace_id"]],
            ["langfuse-observation-id", res["observation_id"]],
            ["langfuse-tags", res["headers_sent"].get("langfuse-tags", "")],
            ["응답 요약", res["answer"][:80] + "..."],
        ],
    )
    visualizer.save_mermaid_html(
        "ch04_langfuse_gateway.html",
        "Ch.04 Zero-Code Langfuse AI Gateway & 표준 헤더 거버넌스",
        'flowchart LR\n'
        '  A["App Container\\n(No Langfuse SDK)"] -- "OPENAI_BASE_URL +\\nlangfuse-* headers (<=8KiB)" --> G["Langfuse AI Gateway\\n(:8080/openai/v1 · FULL)"]\n'
        '  G -- "PII Masked Ingestion v4" --> L["Langfuse v4 Server\\n(:3000)"]\n'
        '  G -- "langfuse-trace-id\\nlangfuse-observation-id" --> A',
        note="애플리케이션 코드에 Langfuse SDK를 한 줄도 넣지 않고 표준 OpenAI 클라이언트 설정만으로 중앙 추적과 메타데이터 태깅을 완성합니다.",
    )


if __name__ == "__main__":
    main()

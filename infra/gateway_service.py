"""Langfuse AI Gateway Compatible Service (:8080/openai/v1).

Zero-Code OpenAI 클라이언트의 요청(`OPENAI_BASE_URL=http://localhost:8080/openai/v1`)을 수신하여:
1. `langfuse-environment`, `langfuse-tags`, `langfuse-metadata`(<= 8 KiB), `langfuse-session-id` 헤더를 파싱한다.
2. W3C `traceparent` (`00-<32hex>-<16hex>-<flags>`)가 전달되면 동일 `trace_id`와 부모 `span_id`로 병합한다.
3. 수집 모드 `FULL` 기준에 따라 마스킹된 입출력 원문을 Langfuse 서버(`/api/public/ingestion`)에 적재한다.
4. `UPSTREAM_OPENAI_API_KEY`가 설정되어 있으면 실제 상용 LLM으로 프록시하고, 없으면 결정론적 PayLaw 응답을 반환한다.
5. HTTP 응답 헤더로 `langfuse-trace-id`와 `langfuse-observation-id`를 반환한다(Ch.04/05/07 연동).
"""

from __future__ import annotations

import base64
import json
import os
import re
import time
import uuid
from datetime import datetime, timezone
from typing import Any

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from shared.pii_masker import mask_pii

MAX_METADATA_BYTES = 8 * 1024  # 8 KiB
TRACEPARENT_RE = re.compile(r"^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$")

app = FastAPI(title="PayLaw-Guard Langfuse AI Gateway", version="2.0.0")
_RECENT_TRACES: list[dict[str, Any]] = []


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_traceparent(header_val: str | None) -> tuple[str, str | None]:
    """Extract (trace_id, parent_observation_id) from W3C traceparent or generate a new trace_id."""
    if header_val:
        match = TRACEPARENT_RE.match(header_val.strip().lower())
        if match:
            trace_id, parent_span_id, _ = match.groups()
            if trace_id != "0" * 32:
                return trace_id, parent_span_id
    return uuid.uuid4().hex, None


def _ingest_to_langfuse(
    *,
    trace_id: str,
    observation_id: str,
    parent_observation_id: str | None,
    environment: str,
    tags: list[str],
    session_id: str | None,
    metadata: dict[str, Any],
    model: str,
    messages: list[dict[str, Any]],
    output_text: str,
    start_iso: str,
    end_iso: str,
    usage: dict[str, int],
) -> bool:
    """Send trace-create + generation-create batch to Langfuse Public Ingestion API (FULL mode)."""
    host = os.getenv("LANGFUSE_HOST", "http://localhost:3000").rstrip("/")
    pub = os.getenv("LANGFUSE_PUBLIC_KEY", "pk-lf-paylaw-guard-public")
    sec = os.getenv("LANGFUSE_SECRET_KEY", "sk-lf-paylaw-guard-secret")
    token = base64.b64encode(f"{pub}:{sec}".encode("utf-8")).decode("ascii")

    merged_meta = {
        **metadata,
        "collection_mode": "FULL",
        "langfuse_environment": environment,
        "gateway": "paylaw-ai-gateway",
    }
    batch = [
        {
            "id": str(uuid.uuid4()),
            "timestamp": start_iso,
            "type": "trace-create",
            "body": {
                "id": trace_id,
                "timestamp": start_iso,
                "name": metadata.get("trace_name", "paylaw-gateway-chat"),
                "sessionId": session_id,
                "tags": tags,
                "environment": environment,
                "input": messages,
                "output": output_text,
                "metadata": merged_meta,
            },
        },
        {
            "id": str(uuid.uuid4()),
            "timestamp": end_iso,
            "type": "generation-create",
            "body": {
                "id": observation_id,
                "traceId": trace_id,
                "parentObservationId": parent_observation_id,
                "name": "ai-gateway-generation",
                "startTime": start_iso,
                "endTime": end_iso,
                "model": model,
                "input": messages,
                "output": output_text,
                "usage": {
                    "input": usage["prompt_tokens"],
                    "output": usage["completion_tokens"],
                    "total": usage["total_tokens"],
                    "unit": "TOKENS",
                },
                "metadata": merged_meta,
            },
        },
    ]
    try:
        resp = httpx.post(
            f"{host}/api/public/ingestion",
            headers={
                "Authorization": f"Basic {token}",
                "Content-Type": "application/json",
                "x-langfuse-ingestion-version": "4",
            },
            json={"batch": batch},
            timeout=3.0,
        )
        return resp.status_code in (200, 201, 207)
    except Exception:
        return False


def _synthesize_paylaw_answer(messages: list[dict[str, Any]]) -> str:
    """Deterministic FULL-mode completion when UPSTREAM_OPENAI_API_KEY is not configured."""
    joined = "\n".join(str(m.get("content", "")) for m in messages)
    masked = mask_pii(joined)
    if "2027" in masked or "10,750" in masked or "10750" in masked:
        return (
            "[PayLaw-Guard AI Gateway] 2027년 개정 기준 시급 10,750원(주 40시간·월 209시간 환산 2,246,750원) 및 "
            "근로기준법 제56조·취업규칙 유리조건 우선 원칙을 적용해 안내합니다. "
            "본 안내는 참고용이며 최종 법적 판단은 공인노무사 및 HR 부서 확인이 필요합니다."
        )
    return (
        "[PayLaw-Guard AI Gateway] 2026년 최저임금 시급 10,320원(월 209시간 기준 2,156,880원) 및 "
        "근로기준법 제56조(연장 1.5배)·취업규칙 제15조(야간 가산 0.6배 유리조건 우선)를 적용해 안내합니다. "
        "본 안내는 참고용이며 법적 효력을 갖는 유권해석이 아닙니다."
    )


@app.get("/health")
async def health() -> dict[str, Any]:
    return {"status": "ok", "service": "langfuse-ai-gateway", "collection_mode": "FULL"}


@app.get("/gateway/recent-traces")
async def recent_traces() -> dict[str, Any]:
    return {"count": len(_RECENT_TRACES), "traces": _RECENT_TRACES[-20:]}


@app.post("/openai/v1/chat/completions")
async def chat_completions(request: Request) -> JSONResponse:
    start_iso = _now_iso()
    t0 = time.perf_counter()
    payload = await request.json()

    env_header = request.headers.get("langfuse-environment", os.getenv("APP_ENV", "dev"))
    raw_tags = request.headers.get("langfuse-tags", "")
    tags = [t.strip() for t in raw_tags.split(",") if t.strip()]
    session_id = request.headers.get("langfuse-session-id")
    raw_meta = request.headers.get("langfuse-metadata")

    metadata: dict[str, Any] = {}
    if raw_meta:
        meta_bytes = len(raw_meta.encode("utf-8"))
        if meta_bytes > MAX_METADATA_BYTES:
            raise HTTPException(
                status_code=400,
                detail=f"langfuse-metadata exceeds 8 KiB limit ({meta_bytes} bytes > {MAX_METADATA_BYTES} bytes)",
            )
        try:
            parsed = json.loads(raw_meta)
            if isinstance(parsed, dict):
                metadata = parsed
        except json.JSONDecodeError as exc:
            raise HTTPException(status_code=400, detail=f"Invalid JSON in langfuse-metadata: {exc}") from exc

    trace_id, parent_obs_id = parse_traceparent(request.headers.get("traceparent"))
    observation_id = uuid.uuid4().hex[:16]

    model = str(payload.get("model", "gpt-4.1-mini"))
    raw_messages = payload.get("messages", [])
    safe_messages = [
        {**m, "content": mask_pii(str(m.get("content", "")))} if isinstance(m, dict) else m
        for m in raw_messages
    ]

    upstream_key = os.getenv("UPSTREAM_OPENAI_API_KEY", "").strip()
    upstream_base = os.getenv("UPSTREAM_OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")

    if upstream_key:
        async with httpx.AsyncClient(timeout=600.0) as client:
            up_resp = await client.post(
                f"{upstream_base}/chat/completions",
                headers={"Authorization": f"Bearer {upstream_key}", "Content-Type": "application/json"},
                json={**payload, "messages": safe_messages},
            )
            up_resp.raise_for_status()
            body = up_resp.json()
            output_text = body["choices"][0]["message"]["content"]
            usage = body.get("usage", {"prompt_tokens": 64, "completion_tokens": 48, "total_tokens": 112})
    else:
        output_text = _synthesize_paylaw_answer(safe_messages)
        prompt_tokens = max(16, sum(len(str(m.get("content", ""))) // 3 for m in safe_messages))
        completion_tokens = max(16, len(output_text) // 3)
        usage = {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": prompt_tokens + completion_tokens,
        }
        body = {
            "id": f"chatcmpl-{observation_id}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": model,
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": output_text},
                    "finish_reason": "stop",
                }
            ],
            "usage": usage,
        }

    end_iso = _now_iso()
    ingested = _ingest_to_langfuse(
        trace_id=trace_id,
        observation_id=observation_id,
        parent_observation_id=parent_obs_id,
        environment=env_header,
        tags=tags,
        session_id=session_id,
        metadata=metadata,
        model=model,
        messages=safe_messages,
        output_text=output_text,
        start_iso=start_iso,
        end_iso=end_iso,
        usage=usage,
    )

    _RECENT_TRACES.append(
        {
            "trace_id": trace_id,
            "observation_id": observation_id,
            "parent_observation_id": parent_obs_id,
            "environment": env_header,
            "tags": tags,
            "session_id": session_id,
            "metadata": metadata,
            "input": safe_messages,
            "output": output_text,
            "ingested_to_langfuse": ingested,
            "latency_ms": round((time.perf_counter() - t0) * 1000, 2),
        }
    )

    return JSONResponse(
        content=body,
        headers={
            "langfuse-trace-id": trace_id,
            "langfuse-observation-id": observation_id,
        },
    )

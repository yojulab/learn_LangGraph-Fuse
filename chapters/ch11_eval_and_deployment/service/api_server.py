"""Ch 11-3: FastAPI + SSE 실시간 스트리밍 및 사용자 피드백 API 서버."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from agent_core.observability.langfuse_client import build_langfuse_callbacks, get_langfuse_client
from chapters.ch09_production_package.graphs.travel_graph import build_travel_graph

app = FastAPI(title="LangGraph · LangFuse Production Agent API", version="1.0.0")


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1)
    session_id: str = Field(default="prod-session")
    user_id: str = Field(default="anonymous")


class FeedbackRequest(BaseModel):
    trace_id: str
    score: float = Field(..., ge=0.0, le=1.0)
    comment: str = ""


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "healthy"}


@app.post("/chat/stream")
async def chat_stream(req: ChatRequest) -> StreamingResponse:
    """Stream LangGraph node updates over Server-Sent Events (SSE)."""
    graph = build_travel_graph()
    callbacks = build_langfuse_callbacks(
        session_id=req.session_id,
        user_id=req.user_id,
        tags=["ch11", "sse"],
    )

    async def event_generator() -> AsyncIterator[str]:
        initial_state = {
            "query": req.query,
            "intent": "",
            "agent_outputs": [],
            "final_answer": "",
            "fallback_mode": "none",
        }
        config = {"callbacks": callbacks} if callbacks else {}
        for chunk in graph.stream(initial_state, config=config, stream_mode="updates"):
            payload = json.dumps(chunk, ensure_ascii=False, default=str)
            yield f"data: {payload}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.post("/feedback")
def submit_feedback(req: FeedbackRequest) -> dict[str, str | float]:
    """Record user thumbs-up/down score into LangFuse."""
    client = get_langfuse_client()
    if client is not None:
        client.score(
            trace_id=req.trace_id,
            name="user_feedback",
            value=req.score,
            comment=req.comment,
        )
        return {"status": "recorded_in_langfuse", "score": req.score}
    return {"status": "recorded_locally", "score": req.score}

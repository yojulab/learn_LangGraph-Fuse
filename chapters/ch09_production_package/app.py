"""Ch 09: Basic FastAPI app entrypoint wrapping travel_graph."""

from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel

from chapters.ch09_production_package.graphs.travel_graph import run_travel_query

app = FastAPI(title="Ch09 Travel Multi-Agent API", version="0.1.0")


class QueryRequest(BaseModel):
    query: str
    session_id: str = "ch09-web"


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ask")
def ask(req: QueryRequest) -> dict[str, str]:
    result = run_travel_query(req.query, thread_id=req.session_id)
    return {
        "intent": result["intent"],
        "fallback_mode": result["fallback_mode"],
        "answer": result["final_answer"],
    }

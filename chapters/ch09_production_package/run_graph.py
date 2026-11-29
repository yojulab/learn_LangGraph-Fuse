"""Ch 09: CLI entrypoint for the production travel multi-agent graph."""

from __future__ import annotations

import argparse

from agent_core.observability.langfuse_client import build_langfuse_callbacks
from chapters.ch09_production_package.graphs.travel_graph import run_travel_query


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Ch09 Travel Multi-Agent Graph")
    parser.add_argument(
        "--query",
        default="제주도 1박 2일 날씨와 해산물 맛집, 어울리는 와인을 추천해줘.",
        help="User query string",
    )
    parser.add_argument("--session-id", default="cli-session", help="LangFuse session ID")
    args = parser.parse_args()

    callbacks = build_langfuse_callbacks(session_id=args.session_id, tags=["ch09", "cli"])
    result = run_travel_query(args.query, callbacks=callbacks, thread_id=args.session_id)

    print(f"Intent        : {result['intent']}")
    print(f"Fallback Tier : {result['fallback_mode']}")
    print("Final Answer  :")
    print(result["final_answer"])


if __name__ == "__main__":
    main()

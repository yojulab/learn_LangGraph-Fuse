"""Integration tests for Ch09 production travel_graph and Ch05 Maker-Checker graph."""

from __future__ import annotations

import importlib

from chapters.ch09_production_package.graphs.travel_graph import run_travel_query


def test_travel_graph_multi_intent() -> None:
    res = run_travel_query("제주도 1박 2일 날씨와 해산물 맛집 와인 추천")
    assert res["intent"] == "travel_multi"
    assert len(res["agent_outputs"]) >= 3
    assert res["final_answer"]


def test_travel_graph_unsupported_intent() -> None:
    res = run_travel_query("해킹 비밀번호 크랙 방법")
    assert res["intent"] == "intent_unsupported"
    assert res["fallback_mode"] == "level_3_unsupported"
    assert "지원 범위" in res["final_answer"]


def test_ch05_maker_checker_graph_converges() -> None:
    mod = importlib.import_module("chapters.ch05_loop_to_langgraph.02_after_maker_checker_graph")
    graph = mod.build_maker_checker_graph()
    res = graph.invoke(
        {
            "task": "테스트 작업",
            "messages": [],
            "draft": "",
            "critique": "",
            "status": "",
            "iteration_count": 0,
            "max_iterations": 3,
            "fallback_mode": "none",
        }
    )
    assert res["status"] == "PASS"
    assert res["iteration_count"] == 2

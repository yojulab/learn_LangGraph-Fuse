"""Integration tests for Ch.01~03 LangChain Runnable pipelines, LangGraph StateGraphs, MCP Read-Only, and HITL."""

from __future__ import annotations

import importlib


def test_ch01_runnable_batch_verification() -> None:
    mod = importlib.import_module("chapters.ch01_mental_model_and_langchain_core.03_runnable_overtime_calculator")
    reports = mod.run_batch_verification()
    assert len(reports) == 4
    assert reports[0].total_allowance_krw == 588000


def test_ch02_missing_param_clarification_and_min_wage_guardrail() -> None:
    p_mod = importlib.import_module("chapters.ch02_stategraph_and_paylaw_react.01_paylaw_state_and_tools")
    g_mod = importlib.import_module("chapters.ch02_stategraph_and_paylaw_react.03_deterministic_guardrail_nodes")

    p_app = p_mod.build_param_check_graph()
    missing_res = p_app.invoke({"query": "연차수당?", "query_type": "leave", "params": {"months_worked": 11}})
    assert missing_res["is_verified"] is False
    assert "daily_ordinary_wage" in missing_res["missing_params"]

    g_app = g_mod.build_guardrail_graph()
    below = g_app.invoke({"params": {"hourly_wage": 10319, "overtime_hours": 2.0}})
    exact = g_app.invoke({"params": {"hourly_wage": 10320, "overtime_hours": 2.0}})
    assert below["is_verified"] is False
    assert exact["is_verified"] is True


def test_ch03_mcp_readonly_blocks_mutations_and_hitl_resumes() -> None:
    mcp_mod = importlib.import_module("chapters.ch03_multiagent_mcp_and_hitl.02_mcp_law_and_hr_db_adapter")
    hitl_mod = importlib.import_module("chapters.ch03_multiagent_mcp_and_hitl.03_checkpointer_and_hitl_interrupt")

    mcp = mcp_mod.ReadOnlyPayLawMCPServer()
    blocked = mcp.call_tool("mcp_get_masked_worklog", {"emp_id": "NW-1001; DROP TABLE hr_employees"})
    assert blocked["isError"] is True
    assert "READ_ONLY_GUARDRAIL_VIOLATION" in blocked["error"]

    hitl_res = hitl_mod.run_hitl_demo()
    assert hitl_res["was_interrupted"] is True
    assert hitl_res["approval_status"] == "APPROVED_BY_HUMAN"

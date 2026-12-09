"""Ch.02 완료 기준 테스트: thread_id 멀티턴 유지 및 100만 원 이상 HITL interrupt -> Command(resume=...) 검증."""

from __future__ import annotations

from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from chapters.ch02_langgraph_single.graph_tool_first import build_single_agent_graph


def test_ch02_multiturn_thread_memory_and_pii_masking() -> None:
    graph = build_single_agent_graph(InMemorySaver())
    cfg = {"configurable": {"thread_id": "thread-emp-101"}}

    # 1턴: 시급 20,000원 + 연장 5시간 (150,000원) + PII 포함
    turn1 = graph.invoke(
        {
            "messages": [
                HumanMessage(
                    content="제 연락처는 010-1234-5678입니다. 시급 20,000원이고 연장 5시간 일했어요."
                )
            ]
        },
        config=cfg,
    )
    assert turn1["audit_report"]["calculated_amount"] == 150_000
    assert "010-1234-5678" not in turn1["audit_report"]["explanation"]
    assert "010-****-****" in turn1["audit_report"]["explanation"]

    # 2턴: 시급 생략하고 연장 10시간만 언급 -> 이전 턴 상태(시급 20,000원) 유지로 300,000원 계산
    turn2 = graph.invoke(
        {"messages": [HumanMessage(content="그럼 연장 10시간 일하면 수당이 얼마인가요?")]},
        config=cfg,
    )
    assert turn2["audit_report"]["base_hourly_wage"] == 20_000
    assert turn2["audit_report"]["calculated_amount"] == 300_000
    assert len(turn2["messages"]) >= 4


def test_ch02_high_value_hitl_interrupt_and_command_resume_approve() -> None:
    graph = build_single_agent_graph(InMemorySaver())
    cfg = {"configurable": {"thread_id": "thread-hitl-approve"}}

    # 시급 25,000원 × 1.5 × 28시간 = 1,050,000원 (>= 1,000,000원 -> interrupt 발동)
    paused = graph.invoke(
        {"messages": [HumanMessage(content="시급 25,000원 누락 연장 28시간 정산 요청합니다.")]},
        config=cfg,
    )
    assert "__interrupt__" in paused
    snapshot = graph.get_state(cfg)
    assert snapshot.next == ("hitl_approval_gate",)

    resumed = graph.invoke(
        Command(resume={"approved": True, "reviewer": "HR_TEAM_LEAD"}),
        config=cfg,
    )
    assert "__interrupt__" not in resumed
    assert resumed["is_high_risk"] is True
    assert resumed["audit_report"]["calculated_amount"] == 1_050_000
    assert resumed["audit_report"]["requires_hr_approval"] is True
    assert "HR_TEAM_LEAD" in resumed["audit_report"]["explanation"]


def test_ch02_high_value_hitl_interrupt_and_reject() -> None:
    graph = build_single_agent_graph(InMemorySaver())
    cfg = {"configurable": {"thread_id": "thread-hitl-reject"}}

    paused = graph.invoke(
        {"messages": [HumanMessage(content="시급 40,000원 연장 20시간 정산 요청합니다.")]},
        config=cfg,
    )
    assert "__interrupt__" in paused

    rejected = graph.invoke(
        Command(resume={"approved": False, "reviewer": "HR_AUDITOR", "note": "근태 증빙 미첨부"}),
        config=cfg,
    )
    assert rejected["audit_report"]["calculated_amount"] == 0
    assert "반려" in rejected["audit_report"]["explanation"]

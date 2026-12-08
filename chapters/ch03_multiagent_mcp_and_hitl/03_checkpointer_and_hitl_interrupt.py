"""Ch.03 - 03: Checkpointer 감사 추적(Audit Trail) 및 고위험 노무 질의 HITL interrupt/resume 워크플로우."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import paylaw_core  # noqa: E402
import visualizer  # noqa: E402


class HITLAuditState(TypedDict, total=False):
    query: str
    draft_opinion: str
    requires_hitl: bool
    approver_id: str
    approval_status: str
    final_notice: str


def draft_legal_opinion_node(state: HITLAuditState) -> dict[str, Any]:
    risk = paylaw_core.classify_security_and_risk(state["query"])
    laws = paylaw_core.search_labor_law("해고 제23조 퇴직금", top_k=2)
    titles = ", ".join(a["article_id"] for a in laws)
    draft = f"[초안] 질의 '{state['query'][:45]}...' 관련 검토 근거: {titles} 및 취업규칙 제45조"
    return {"draft_opinion": draft, "requires_hitl": risk["requires_hitl"]}


def human_approval_gate_node(state: HITLAuditState) -> dict[str, Any]:
    if not state.get("requires_hitl"):
        return {
            "approver_id": "SYSTEM_AUTO",
            "approval_status": "AUTO_APPROVED",
            "final_notice": state["draft_opinion"],
        }

    # 고위험 해고·징계·퇴직금 분쟁 사안 -> 실행 일시 정지 후 노무사/인사팀 검토 대기
    review_decision = interrupt(
        {
            "alert": "고위험 노무 처분(해고/징계/정산 분쟁) 감지",
            "draft_opinion": state["draft_opinion"],
            "instruction": "승인 여부(approved) 및 노무사 보완 의견(note)을 입력하세요.",
        }
    )
    approved = bool(review_decision.get("approved", False))
    reviewer = str(review_decision.get("reviewer", "공인노무사_박정훈"))
    note = str(review_decision.get("note", ""))

    if not approved:
        return {
            "approver_id": reviewer,
            "approval_status": "REJECTED_BY_HUMAN",
            "final_notice": f"[발송 보류 - {reviewer}] 사유: {note}",
        }
    return {
        "approver_id": reviewer,
        "approval_status": "APPROVED_BY_HUMAN",
        "final_notice": f"{state['draft_opinion']} | [노무사 검토 완료({reviewer})]: {note}",
    }


def build_hitl_audit_graph(checkpointer: Any | None = None):
    cp = checkpointer or MemorySaver()
    g = StateGraph(HITLAuditState)
    g.add_node("draft", draft_legal_opinion_node)
    g.add_node("approval_gate", human_approval_gate_node)
    g.add_edge(START, "draft")
    g.add_edge("draft", "approval_gate")
    g.add_edge("approval_gate", END)
    return g.compile(checkpointer=cp)


def run_hitl_demo() -> dict[str, Any]:
    cp = MemorySaver()
    graph = build_hitl_audit_graph(cp)
    cfg = {"configurable": {"thread_id": "audit-dismissal-2026-001"}}

    # 1차 실행: interrupt()에서 자동 일시 정지
    paused = graph.invoke(
        {"query": "부당해고 분쟁 예방을 위한 수습 2개월 차 직원 해고 통지 및 퇴직금 정산 기준 검토"},
        config=cfg,
    )
    # 2차 재개: 공인노무사가 서면통지(근로기준법 제27조) 보완 지시를 추가하여 승인
    resumed = graph.invoke(
        Command(
            resume={
                "approved": True,
                "reviewer": "자문노무사_이지훈",
                "note": "근로기준법 제23조 정당한 사유 소명 자료 및 제27조 서면 통지 절차를 반드시 선행할 것.",
            }
        ),
        config=cfg,
    )
    history_len = len(list(graph.get_state_history(cfg)))
    return {
        "was_interrupted": "__interrupt__" in paused,
        "approval_status": resumed["approval_status"],
        "approver_id": resumed["approver_id"],
        "checkpoint_snapshots": history_len,
        "final_notice": resumed["final_notice"],
    }


if __name__ == "__main__":
    demo = run_hitl_demo()
    visualizer.render_cli_table(
        "[Ch.03-03] 고위험 노무 질의 HITL interrupt/resume & Checkpointer 감사 추적",
        ["감사 항목", "결과"],
        [[k, str(v)] for k, v in demo.items()],
    )

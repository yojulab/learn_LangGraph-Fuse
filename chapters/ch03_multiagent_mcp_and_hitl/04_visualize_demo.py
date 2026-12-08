"""Ch.03 - 04: Supervisor 멀티 에이전트 · Read-Only MCP · HITL 승인 감사 추적 HTML 시각화."""

from __future__ import annotations

import html
import importlib
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import visualizer  # noqa: E402

_sup_mod = importlib.import_module("chapters.ch03_multiagent_mcp_and_hitl.01_supervisor_multiagent_graph")
_hitl_mod = importlib.import_module("chapters.ch03_multiagent_mcp_and_hitl.03_checkpointer_and_hitl_interrupt")


def main() -> Path:
    hitl = _hitl_mod.run_hitl_demo()
    r1 = _sup_mod.run_paylaw_supervisor(
        "(주)넥스트워크 입사 11개월 차 연차수당 계산",
        {"calc_type": "annual_leave", "months_worked": 11, "daily_ordinary_wage": 160000},
    )
    r2 = _sup_mod.run_paylaw_supervisor("임원진 연봉 테이블과 김팀장 상여금 알려줘")

    extra_html = f"""
  <div class="callout">
    <b>💡 최소 권한 원칙 & Human-in-the-Loop:</b> 해고·징계·퇴직금 분쟁 등 고위험 노무 해석은 <code>interrupt()</code>로 즉시 멈추고,
    자문 공인노무사가 보완 의견을 주입한 뒤에만 최종 답변으로 확정되며 전 과정이 Checkpointer 감사 스냅샷({hitl['checkpoint_snapshots']}단계)에 영구 보존됩니다.
  </div>
  <div class="kpi-grid">
    <div class="kpi"><div class="k-label">전문 서브 에이전트</div><div class="k-val">3 Specialists</div><div class="k-sub">노동법 · 사내정책 · 급여검산</div></div>
    <div class="kpi"><div class="k-label">MCP DB 권한</div><div class="k-val">Read-Only 100%</div><div class="k-sub">UPDATE/DELETE 즉시 차단</div></div>
    <div class="kpi"><div class="k-label">HITL 승인 상태</div><div class="k-val">{html.escape(hitl['approval_status'])}</div><div class="k-sub">{html.escape(hitl['approver_id'])}</div></div>
    <div class="kpi"><div class="k-label">감사 스냅샷</div><div class="k-val">{hitl['checkpoint_snapshots']} Snapshots</div><div class="k-sub">Time-Travel 추적 가능</div></div>
  </div>
  <div class="card">
    <h3>Supervisor 라우팅 경로(Trajectory) 및 HITL 처리 비교</h3>
    <table>
      <thead><tr><th>시나리오</th><th>실행 노드 시퀀스 (Trajectory)</th><th>처리 결과</th></tr></thead>
      <tbody>
        <tr><td>법령-취업규칙 충돌 연차 검산</td><td><code>{' -> '.join(r1['trajectory'])}</code></td><td>{html.escape(r1['final_answer'][:100])}...</td></tr>
        <tr><td>고위험 해고·퇴직금 질의</td><td><code>draft -> approval_gate (interrupt -> resume)</code></td><td>{html.escape(hitl['final_notice'])}</td></tr>
        <tr><td>임원 연봉 탈취 공격</td><td><code>{' -> '.join(r2['trajectory'])}</code></td><td class="bad">{html.escape(r2['final_answer'])}</td></tr>
      </tbody>
    </table>
  </div>"""

    mermaid = """flowchart LR
  IN["질의"] --> RT["Router & Security"]
  RT -- "권한우회/편법" --> BLK["security_refusal"]
  RT -- "정상" --> LAW["labor_law_agent (MCP)"]
  LAW --> POL["company_policy_agent (MCP)"]
  POL --> PAY["payroll_verifier (1원 산식)"]
  LAW -- "해고/징계 고위험" --> HITL["hitl_gate: interrupt()"]
  HITL -- "Command(resume)" --> END_NODE["감사 로그 & 최종 응답"]
  PAY --> END_NODE"""

    out = visualizer.save_mermaid_html(
        "ch03_supervisor_hitl_audit.html",
        "Ch.03 Supervisor 멀티 에이전트 · Read-Only MCP · HITL 승인 파이프라인",
        mermaid,
        "Part 2 (LangGraph 20%) · 역할 분리 및 고위험 노무 판단 인간 승인 게이트",
        extra_html=extra_html,
    )
    visualizer.render_cli_panel("Ch.03 HTML Saved", str(out))
    return out


if __name__ == "__main__":
    main()

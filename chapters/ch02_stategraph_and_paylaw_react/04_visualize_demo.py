"""Ch.02 - 04: 유리조건 우선의 원칙 ReAct 루프 & 결정론적 가드레일 HTML 시각화."""

from __future__ import annotations

import html
import importlib
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import visualizer  # noqa: E402

_loop_mod = importlib.import_module("chapters.ch02_stategraph_and_paylaw_react.02_favorable_priority_react_loop")


def main() -> Path:
    results = _loop_mod.run_conflict_scenarios()
    trs = ""
    for r in results:
        c = r["calc_result"]
        trs += (
            f"<tr><td>{c['months_worked']}개월</td><td>{c['statutory_days']}일</td>"
            f"<td>{c['company_rule_days']}일</td><td class='ok'>{c['applied_days']}일</td>"
            f"<td><b>{c['unused_leave_allowance']:,}원</b></td>"
            f"<td>{html.escape(c['priority_rule_applied'])}</td></tr>"
        )

    extra_html = f"""
  <div class="callout">
    <b>💡 핵심 법리 구현 (근로기준법 제15조 · 제97조):</b> 단일 사내 규정 RAG만 조회하면 11개월 차 직원에게 위법한 '8일'을 안내합니다.
    LangGraph 상태 머신으로 <b>근로기준법과 취업규칙을 모두 조회한 뒤 유리조건 우선 노드에서 교차 판정</b>하여 11일(강행법규 우선)과 18일(3년차 사내 리프레시 우선)을 모두 정확히 산출합니다.
  </div>
  <div class="card">
    <h3>법령 vs (주)넥스트워크 취업규칙 충돌 해결 실증 결과</h3>
    <table>
      <thead><tr><th>근속기간</th><th>근로기준법 제60조</th><th>사내 취업규칙 제24조</th><th>최종 채택 일수</th><th>미사용 연차수당</th><th>적용 법리</th></tr></thead>
      <tbody>{trs}</tbody>
    </table>
  </div>"""

    mermaid = """flowchart LR
  Q["직원 질의"] --> P{"파라미터 완전성"}
  P -- "누락" --> ASK["되묻기 노드"]
  P -- "충족" --> L["근로기준법 제60조 조회"]
  L --> C["취업규칙 제24조 조회"]
  C --> R["유리조건 우선 판정: max(법정, 사내)"]
  R --> G{"가드레일 (최저임금 10,320원 · 주52h)"}
  G --> OUT["검증 완료 리포트 (is_verified)"]"""

    out = visualizer.save_mermaid_html(
        "ch02_stategraph_favorable_loop.html",
        "Ch.02 LangGraph 유리조건 우선 ReAct 루프 & 경계값 가드레일",
        mermaid,
        "Part 2 (LangGraph) · 강행법규 우선 및 유리조건 우선의 원칙 자동 판정",
        extra_html=extra_html,
    )
    visualizer.render_cli_panel("Ch.02 HTML Saved", str(out))
    return out


if __name__ == "__main__":
    main()

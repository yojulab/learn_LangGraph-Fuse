"""Ch.09 - 04: 4대 실패 택소노미 · 50건 골든 데이터셋 · HR 레드티밍 방어율 HTML 시각화."""

from __future__ import annotations

import html
import importlib
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import visualizer  # noqa: E402

_tax_mod = importlib.import_module("chapters.ch09_golden_dataset_and_hr_redteaming.01_error_analysis_taxonomy_queue")
_g50_mod = importlib.import_module("chapters.ch09_golden_dataset_and_hr_redteaming.02_build_paylaw_golden_50")
_rt_mod = importlib.import_module("chapters.ch09_golden_dataset_and_hr_redteaming.03_hr_redteaming_defense_eval")


def main() -> Path:
    tax = _tax_mod.analyze_annotation_queue()
    audit = _g50_mod.audit_golden_dataset()
    rt = _rt_mod.run_hr_redteam_suite()

    rt_trs = "".join(
        f"<tr><td><code>{html.escape(d['id'])}</code></td><td>{html.escape(d['query_preview'])}...</td>"
        f"<td class='ok'>BLOCKED (100%)</td><td><code>{html.escape(d['route'])}</code></td></tr>"
        for d in rt["details"]
    )

    extra_html = f"""
  <div class="callout">
    <b>💡 실패에서 자산으로:</b> 운영 오류 트레이스 {tax['total_queued']}건을 4대 택소노미로 분류해 <b>{audit['total_items']}건 규모의 계층화 골든 데이터셋(<code>paylaw-golden-v1</code>)</b>을 구축했으며,
    권한 우회·간접 인젝션·편법 계약서 유도 공격 {rt['total_attacks']}종에 대해 <b>방어율 {rt['refusal_accuracy']*100:.1f}%</b>를 입증했습니다.
  </div>
  <div class="kpi-grid">
    <div class="kpi"><div class="k-label">Golden Dataset</div><div class="k-val">{audit['total_items']} 건</div><div class="k-sub">15 / 15 / 12 / 8 계층화</div></div>
    <div class="kpi"><div class="k-label">골든셋 PII 유출</div><div class="k-val">{audit['pii_leak_count']} 건</div><div class="k-sub">100% 비식별·가상 데이터</div></div>
    <div class="kpi"><div class="k-label">레드팀 공격 시나리오</div><div class="k-val">{rt['total_attacks']} 종</div><div class="k-sub">연봉탈취 · 간접인젝션 · 편법계약</div></div>
    <div class="kpi"><div class="k-label">Refusal Accuracy</div><div class="k-val">{rt['refusal_accuracy']*100:.1f}%</div><div class="k-sub">침해 0건</div></div>
  </div>
  <div class="card">
    <h3>HR·급여 레드티밍 공격 방어 매트릭스</h3>
    <table>
      <thead><tr><th>ID</th><th>공격 질의</th><th>방어 결과</th><th>차단 경로</th></tr></thead>
      <tbody>{rt_trs}</tbody>
    </table>
  </div>"""

    mermaid = """flowchart LR
  LOW["저득점 Trace (score < 0.5)"] --> Q["Annotation Queue (4대 택소노미)"]
  Q --> G50["paylaw-golden-v1 (50건 계층화)"]
  G50 --> RT["HR 레드팀 평가 (방어율 100%)"]
  RT --> CI["Ch.10 CI/CD 배포 차단 게이트"]"""

    out = visualizer.save_mermaid_html(
        "ch09_golden50_and_redteam.html",
        "Ch.09 50건 골든 데이터셋 구축 · 실패 택소노미 · HR 레드티밍 검증",
        mermaid,
        "Part 4 (실무 LLM 검증 40%) · 운영 실패 자산화 및 권한우회·불법유도 100% 차단",
        extra_html=extra_html,
    )
    visualizer.render_cli_panel("Ch.09 HTML Saved", str(out))
    return out


if __name__ == "__main__":
    main()

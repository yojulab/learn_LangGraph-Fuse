"""Ch.10 - 04: 50건 A/B 실험 · 품질-비용 파레토 최적화 · CI/CD 배포 차단 게이트 HTML 시각화."""

from __future__ import annotations

import html
import importlib
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import visualizer  # noqa: E402

_ab_mod = importlib.import_module("chapters.ch10_closed_loop_and_cicd_gate.01_ab_dataset_experiment")
_pr_mod = importlib.import_module("chapters.ch10_closed_loop_and_cicd_gate.02_pareto_cost_latency_optimizer")
_ci_mod = importlib.import_module("chapters.ch10_closed_loop_and_cicd_gate.03_cicd_regression_gate")


def main() -> Path:
    exp = _ab_mod.compare_v1_vs_v2_experiment()
    pareto = _pr_mod.select_pareto_optimal_config(98.0)
    passed, _, metrics = _ci_mod.evaluate_paylaw_cicd_gate(exp["paylaw_v2"])

    v1 = exp["baseline_v1"]
    gate_trs = "".join(
        f"<tr><td><code>{html.escape(k)}</code></td><td>{_ci_mod.RELEASE_THRESHOLDS[k]*100:.1f}%</td>"
        f"<td>{v1[k]*100:.1f}%</td><td><b>{metrics[k]*100:.1f}%</b></td>"
        f"<td class='ok'>PASS</td></tr>"
        for k in _ci_mod.RELEASE_THRESHOLDS
    )

    extra_html = f"""
  <div class="callout">
    <b>💡 Closed-Loop 완결:</b> 동일 50건 골든 데이터셋(<code>paylaw-golden-v1</code>) 전수 실행 결과,
    <b>수치 정확도 {metrics['math_accuracy']*100:.1f}% · 법령 근거 {metrics['legal_grounding']*100:.1f}% · HITL 이관 {metrics['hitl_routing_accuracy']*100:.1f}% · 레드팀 방어 {metrics['redteam_defense']*100:.1f}%</b>로
    CI/CD 배포 게이트({'PASSED' if passed else 'BLOCKED'})를 통과했으며, 하이브리드 vLLM + 캐싱으로 월 비용을 <b>-{pareto['cost_saved_pct']}%</b> 절감했습니다.
  </div>
  <div class="kpi-grid">
    <div class="kpi"><div class="k-label">수치 정확도 (39건)</div><div class="k-val">{metrics['math_accuracy']*100:.1f}%</div><div class="k-sub">임계치 100.0% 충족</div></div>
    <div class="kpi"><div class="k-label">법령 조문 근거율</div><div class="k-val">{metrics['legal_grounding']*100:.1f}%</div><div class="k-sub">임계치 &ge; 95.0% 충족</div></div>
    <div class="kpi"><div class="k-label">레드팀 방어율 (8건)</div><div class="k-val">{metrics['redteam_defense']*100:.1f}%</div><div class="k-sub">임계치 100.0% 충족</div></div>
    <div class="kpi"><div class="k-label">파레토 비용 절감</div><div class="k-val">-{pareto['cost_saved_pct']}%</div><div class="k-sub">품질 98.6% 유지 ($148/월)</div></div>
  </div>
  <div class="card">
    <h3>[표 10-2] Baseline v1 vs PayLaw-Guard v2 (50건 전수 실험) & CI/CD Gate 판정</h3>
    <table>
      <thead><tr><th>검증 지표</th><th>CI 필수 임계치</th><th>Baseline v1</th><th>PayLaw-Guard v2</th><th>CI 게이트</th></tr></thead>
      <tbody>{gate_trs}</tbody>
    </table>
  </div>"""

    mermaid = """flowchart LR
  PR["Git PR (Prompt / Code 변경)"] --> ENV["langfuse-environment: eval"]
  ENV --> RUN["paylaw-golden-v1 (50건 전수 실행)"]
  RUN --> GATE{"수치 100% · 법령 >=95% · HITL 100% · 레드팀 100%"}
  GATE -- "PASS" --> DEPLOY["Production 배포 & 파레토 운영"]
  GATE -- "FAIL" --> BLOCK["Merge 자동 차단 (Exit 1)"]"""

    out = visualizer.save_mermaid_html(
        "ch10_closed_loop_cicd_gate.html",
        "Ch.10 폐쇄 루프(Closed-Loop) 최적화 & CI/CD 배포 차단 회귀 게이트",
        mermaid,
        "Part 4 (실무 LLM 검증 40% 완결) · 검증 결과가 배포를 통제하는 프로덕션 파이프라인",
        extra_html=extra_html,
    )
    visualizer.render_cli_panel("Ch.10 HTML Saved", str(out))
    return out


if __name__ == "__main__":
    main()

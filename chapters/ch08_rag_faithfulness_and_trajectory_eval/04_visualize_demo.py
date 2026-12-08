"""Ch.08 - 04: 법률 3대 루브릭 · Observation 경로 평가 · 노무사 Cohen's Kappa 보정 HTML 시각화."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import visualizer  # noqa: E402

_cal_mod = importlib.import_module("chapters.ch08_rag_faithfulness_and_trajectory_eval.03_judge_calibration_cohens_kappa")


def main() -> Path:
    cal = _cal_mod.calibrate_judge_on_30_samples()

    extra_html = f"""
  <div class="callout">
    <b>💡 평가기 자체를 검증하라 (Judge Calibration):</b> 보정 전 Naive LLM Judge는 장문 답변 선호와 강행법규 우선 원칙 미인식으로
    노무사 채점과 <code>κ = {cal['unaligned_kappa']}</code>에 그쳤으나, <b>3대 법률 루브릭 + Position-Swap</b> 적용 후 <code>κ = {cal['calibrated_kappa']}</code>(일치율 {cal['calibrated_agreement']*100:.1f}%)를 달성했습니다.
  </div>
  <div class="kpi-grid">
    <div class="kpi"><div class="k-label">노무사 보정 샘플</div><div class="k-val">{cal['sample_size']} 건</div><div class="k-sub">법령 충돌·경계 사례</div></div>
    <div class="kpi"><div class="k-label">보정 전 Kappa</div><div class="k-val">{cal['unaligned_kappa']}</div><div class="k-sub">일치율 {cal['unaligned_agreement']*100:.1f}% (미달)</div></div>
    <div class="kpi"><div class="k-label">보정 후 Kappa</div><div class="k-val">{cal['calibrated_kappa']}</div><div class="k-sub">일치율 {cal['calibrated_agreement']*100:.1f}% (PASS)</div></div>
    <div class="kpi"><div class="k-label">Observation 평가</div><div class="k-val">Span 단위</div><div class="k-sub">도구 선택 · Over-thinking</div></div>
  </div>
  <div class="card">
    <h3>공인노무사 30건 기준 Judge 보정 전후 비교표</h3>
    <table>
      <thead><tr><th>평가기 구성</th><th>단순 일치율</th><th>Cohen's Kappa (κ)</th><th>합격 기준 (κ ≥ 0.80)</th></tr></thead>
      <tbody>
        <tr><td>Naive LLM Judge (보정 전)</td><td>{cal['unaligned_agreement']*100:.1f}%</td><td class="warn">{cal['unaligned_kappa']}</td><td class="bad">FAIL</td></tr>
        <tr><td>3대 법률 루브릭 + Position-Swap Judge</td><td>{cal['calibrated_agreement']*100:.1f}%</td><td class="ok">{cal['calibrated_kappa']}</td><td class="ok">PASS (운영 승인)</td></tr>
      </tbody>
    </table>
  </div>"""

    mermaid = """flowchart LR
  OBS["Langfuse v4 Observation Spans"] --> RUB["3대 법률 루브릭 (인용 · 규범우선 · 최신성)"]
  OBS --> TRJ["경로 평가 (도구 선택 · Over-thinking)"]
  RUB & TRJ --> SWAP["Position-Swap (A,B) vs (B,A)"]
  SWAP --> KAP["노무사 30건 Cohen's Kappa >= 0.80 검증"]"""

    out = visualizer.save_mermaid_html(
        "ch08_trajectory_and_kappa.html",
        "Ch.08 법률 RAG 충실도 · Observation 경로 평가 · Cohen's Kappa 보정",
        mermaid,
        "Part 4 (실무 LLM 검증 40%) · 편향 없는 Observation 단위 정밀 평가 체계",
        extra_html=extra_html,
    )
    visualizer.render_cli_panel("Ch.08 HTML Saved", str(out))
    return out


if __name__ == "__main__":
    main()

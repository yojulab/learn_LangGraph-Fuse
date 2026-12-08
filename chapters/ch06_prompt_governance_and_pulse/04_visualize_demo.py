"""Ch.06 - 04: 무배포 정책 프롬프트 승격 · 게이트웨이 거버넌스 · 급여일 Pulse HTML 시각화."""

from __future__ import annotations

import html
import importlib
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import visualizer  # noqa: E402

_pm_mod = importlib.import_module("chapters.ch06_prompt_governance_and_pulse.01_externalized_policy_prompts")
_pl_mod = importlib.import_module("chapters.ch06_prompt_governance_and_pulse.03_payday_pulse_anomaly_detector")


def main() -> Path:
    sim = _pm_mod.simulate_2027_policy_promotion()
    pulse = _pl_mod.detect_pulse_anomalies()

    pulse_trs = "".join(
        f"<tr><td>{html.escape(r['day'])}</td><td>{r['requests']:,}건</td><td>{r['p95_ms']:,} ms</td>"
        f"<td>{r['error_rate_pct']}%</td><td>${r['cost_usd']:.1f}</td>"
        f"<td class='{'bad' if r['alert_triggered'] else 'ok'}'>{' / '.join(r['alerts']) if r['alert_triggered'] else 'NORMAL'}</td></tr>"
        for r in pulse
    )

    extra_html = f"""
  <div class="callout">
    <b>💡 무배포 정책 전환 & 급여일 스파이크 방어:</b> 2027년 최저임금(10,680원)·식대 비과세(30만원) 개정을 컨테이너 재배포 없이
    <code>staging → production</code> 라벨 승격만으로 즉시 반영하고 프롬프트 토큰까지 <b>-{sim['token_saved_pct']}%</b> 절감했습니다.
  </div>
  <div class="kpi-grid">
    <div class="kpi"><div class="k-label">프롬프트 승격</div><div class="k-val">v{sim['before_version']} → v{sim['after_version']}</div><div class="k-sub">코드 배포 0회 전환</div></div>
    <div class="kpi"><div class="k-label">프롬프트 토큰 절감</div><div class="k-val">-{sim['token_saved_pct']}%</div><div class="k-sub">620 → 310 tok</div></div>
    <div class="kpi"><div class="k-label">급여 기밀 라우팅</div><div class="k-val">vLLM 강제</div><div class="k-sub">외부 모델 유출 차단</div></div>
    <div class="kpi"><div class="k-label">급여일(25일) 스파이크</div><div class="k-val">3,840 req/d</div><div class="k-sub">Pulse 3종 경보 즉시 포착</div></div>
  </div>
  <div class="card">
    <h3>매월 25일(급여일) Pulse 이상치 탐지 타임라인</h3>
    <table>
      <thead><tr><th>일자</th><th>트래픽</th><th>p95 지연</th><th>에러율</th><th>일 비용</th><th>Pulse 판정</th></tr></thead>
      <tbody>{pulse_trs}</tbody>
    </table>
  </div>"""

    mermaid = """flowchart LR
  V2["Prompt v2 (2027 최저임금 10,680원)"] -- "label: staging -> production" --> GW["AI Gateway 거버넌스"]
  GW -- "급여 기밀 태그" --> VLLM["사내 vLLM 강제 라우팅"]
  GW -- "월 예산 Cap 초과" --> VLLM
  GW --> PULSE["Pulse 모니터 (25일 스파이크 경보)"]"""

    out = visualizer.save_mermaid_html(
        "ch06_prompt_promotion_and_pulse.html",
        "Ch.06 무배포 프롬프트 버전 거버넌스 & 급여일(25일) Pulse 알람",
        mermaid,
        "Part 3 (Langfuse v4 30% 완결) · 법령 개정 무중단 반영 및 예산·보안 통제",
        extra_html=extra_html,
    )
    visualizer.render_cli_panel("Ch.06 HTML Saved", str(out))
    return out


if __name__ == "__main__":
    main()

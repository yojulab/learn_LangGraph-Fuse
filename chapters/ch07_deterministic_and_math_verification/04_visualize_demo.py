"""Ch.07 - 04: 4단계 검증 피라미드 · 1원 단위 산식 교차 검산 · 실시간 Score 연동 HTML 시각화."""

from __future__ import annotations

import html
import importlib
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import visualizer  # noqa: E402

_math_mod = importlib.import_module("chapters.ch07_deterministic_and_math_verification.02_programmatic_math_verifier")
_sc_mod = importlib.import_module("chapters.ch07_deterministic_and_math_verification.03_gateway_trace_id_score_sync")


def main() -> Path:
    checks = [
        ("연장18h·야간4h 정밀 일치", _math_mod.verify_payroll_math("overtime", {"hourly_wage": 20000, "overtime_hours": 18, "night_hours": 4, "night_bonus_rate": 0.6}, 588000)),
        ("LLM 암산 10원 오차 적발", _math_mod.verify_payroll_math("overtime", {"hourly_wage": 20000, "overtime_hours": 18, "night_hours": 4, "night_bonus_rate": 0.6}, 588010)),
        ("퇴직금(730일) 정밀 일치", _math_mod.verify_payroll_math("severance", {"avg_daily_wage_3m": 150000, "total_service_days": 730}, 9000000)),
    ]
    scores = _sc_mod.run_gateway_score_feedback_flow()

    trs = "".join(
        f"<tr><td>{html.escape(lbl)}</td><td>{c['truth_krw']:,}원</td><td>{c['llm_claimed_krw']:,}원</td>"
        f"<td class='{'ok' if c['passed'] else 'bad'}'>{c['diff_krw']:,}원</td>"
        f"<td><code>score={c['score']:.1f}</code></td></tr>"
        for lbl, c in checks
    )

    extra_html = f"""
  <div class="callout">
    <b>💡 왜 95% 정확도가 급여 AI에서는 실패인가?</b> 단 10원의 오차도 임금체불 리스크를 낳습니다.
    Tier 1 결정론적 산식 검증기는 LLM 호출 비용 <b>$0</b>으로 오차를 즉시 포착하고, 게이트웨이 <code>langfuse-trace-id</code>({html.escape(scores[0]['traceId'])})에 <code>score=0.0</code>을 실시간 기록합니다.
  </div>
  <div class="card">
    <h3>1원 단위 파이썬 산식 교차 검산 결과 (Tolerance = 0 KRW)</h3>
    <table>
      <thead><tr><th>검산 케이스</th><th>파이썬 산식 정답</th><th>LLM 기재 금액</th><th>오차</th><th>자동 채점</th></tr></thead>
      <tbody>{trs}</tbody>
    </table>
  </div>"""

    mermaid = """flowchart LR
  GW["AI Gateway 응답 + langfuse-trace-id"] --> T1["Tier 1: 스키마 · 조문 정규식 · 단정어 필터"]
  T1 --> MATH["1원 단위 산식 교차 검산 (diff == 0?)"]
  MATH -- "불일치" --> S0["POST /api/public/scores (score=0.0 -> Queue)"]
  MATH -- "일치" --> S1["POST /api/public/scores (score=1.0 -> Tier 2)"]"""

    out = visualizer.save_mermaid_html(
        "ch07_math_verification_pyramid.html",
        "Ch.07 4단계 검증 피라미드 & 1원 단위 산식 교차 검증 · 실시간 Score 연동",
        mermaid,
        "Part 4 (실무 LLM 검증 40%) · 눈대중 테스트(Vibe Check)를 끝내는 코드 기반 검증",
        extra_html=extra_html,
    )
    visualizer.render_cli_panel("Ch.07 HTML Saved", str(out))
    return out


if __name__ == "__main__":
    main()

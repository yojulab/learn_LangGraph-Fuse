"""Ch.01 - 04: 에이전트 3대 요소 · 하이브리드 LLM · RunnableLambda 급여 검산 HTML 시각화."""

from __future__ import annotations

import html
import importlib
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import visualizer  # noqa: E402

_calc_mod = importlib.import_module("chapters.ch01_mental_model_and_langchain_core.03_runnable_overtime_calculator")


def main() -> Path:
    reports = _calc_mod.run_batch_verification()
    trs = "".join(
        f"<tr><td><code>{html.escape(r.emp_id)}</code></td>"
        f"<td>{html.escape(r.grade)}</td>"
        f"<td>{r.overtime_pay_krw:,}원</td>"
        f"<td>{r.night_pay_krw:,}원</td>"
        f"<td>{r.holiday_pay_krw:,}원</td>"
        f"<td><b>{r.total_allowance_krw:,}원</b></td>"
        f"<td class='{'ok' if r.is_weekly_52h_compliant else 'warn'}'>{'JUNSU (OK)' if r.is_weekly_52h_compliant else '52H EXCEEDED'}</td></tr>"
        for r in reports
    )

    extra_html = f"""
  <div class="callout">
    <b>💡 [왜 RunnableLambda로 산식을 분리하나요?]</b> LLM 확률 생성에 급여 곱셈을 맡기면 임금체불 리스크가 발생합니다.
    <b>"계산은 파이썬 코드가 1원 단위까지 결정론적으로, 법령·규정 해설은 LLM이 구조화 JSON으로"</b> 분리하는 것이 검증형 에이전트의 제1원칙입니다.
  </div>
  <div class="kpi-grid">
    <div class="kpi"><div class="k-label">Part 1 비중</div><div class="k-val">10% (4H)</div><div class="k-sub">핵심 블록 압축 습득</div></div>
    <div class="kpi"><div class="k-label">민감 급여 처리</div><div class="k-val">On-Prem vLLM</div><div class="k-sub">사내망 격리 추상화</div></div>
    <div class="kpi"><div class="k-label">김민준(연장18h·야간4h)</div><div class="k-val">{reports[0].total_allowance_krw:,}원</div><div class="k-sub">야간 60% 유리조건 반영</div></div>
    <div class="kpi"><div class="k-label">산술 오차율</div><div class="k-val">0.00%</div><div class="k-sub">RunnableLambda 결정론 보장</div></div>
  </div>
  <div class="card">
    <h3>[표 1-4] Runnable.batch() 기반 임직원 수당 검산 결과</h3>
    <table>
      <thead><tr><th>사번</th><th>직급</th><th>연장(1.5x)</th><th>야간(사내 0.6x)</th><th>휴일(1.5/2.0x)</th><th>총 가산수당</th><th>주 52시간 검증</th></tr></thead>
      <tbody>{trs}</tbody>
    </table>
  </div>"""

    mermaid = """flowchart LR
  IN["HumanMessage (원본 질의)"] --> MASK["RunnableLambda: mask_pii()"]
  MASK --> CALC["RunnableLambda: calculate_overtime_pay()"]
  SYS["SystemMessage (유리조건 우선 지침)"] --> LLM["BaseAIProvider (vLLM / 상용 LLM)"]
  CALC --> TOOL["ToolMessage (1원 단위 정밀 수당 + 제56조)"]
  TOOL --> LLM --> JSON["PayrollVerificationReport (Pydantic JSON)"]"""

    out = visualizer.save_mermaid_html(
        "ch01_langchain_paylaw_foundation.html",
        "Ch.01 AI 에이전트 멘탈 모델 & RunnableLambda 급여 검산 파이프라인",
        mermaid,
        "Part 1 (LangChain 10%) · 계산은 코드가, 해석은 LLM이",
        extra_html=extra_html,
    )
    visualizer.render_cli_panel("Ch.01 HTML Saved", str(out))
    return out


if __name__ == "__main__":
    main()

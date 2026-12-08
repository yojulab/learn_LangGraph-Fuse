"""Ch.04 - 04: 분산 Langfuse v4 · AI Gateway(FULL 모드) · PII 마스킹 HTML 시각화."""

from __future__ import annotations

import html
import importlib
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import visualizer  # noqa: E402

_hc_mod = importlib.import_module("chapters.ch04_langfuse_v4_gateway_and_pii.01_langfuse_v4_stack_healthcheck")
_gw_mod = importlib.import_module("chapters.ch04_langfuse_v4_gateway_and_pii.02_ai_gateway_zerocode_headers")
_pii_mod = importlib.import_module("chapters.ch04_langfuse_v4_gateway_and_pii.03_pii_masking_before_ingestion")


def main() -> Path:
    stack = _hc_mod.inspect_langfuse_v4_stack()
    gw = _gw_mod.run_gateway_zerocode_call("주민번호 910203-1234567 직원의 야간수당 검산")
    pii_rows = _pii_mod.verify_pii_zero_leakage()

    stack_trs = "".join(
        f"<tr><td><b>{html.escape(s['service'])}</b></td><td><code>{html.escape(s['endpoint'])}</code></td>"
        f"<td>{html.escape(s['status'])}</td><td>{html.escape(s['role'])}</td></tr>"
        for s in stack
    )
    pii_trs = "".join(
        f"<tr><td>{html.escape(str(p['masked']))}</td><td><code>{html.escape(str(p['counts']))}</code></td>"
        f"<td class='ok'>0건 (SAFE)</td></tr>"
        for p in pii_rows
    )

    extra_html = f"""
  <div class="callout">
    <b>💡 Zero-Code AI Gateway + PII 방어선:</b> 레거시 컨테이너는 코드 수정 없이 <code>OPENAI_BASE_URL</code>만 게이트웨이로 전환해 <code>FULL</code> 모드로 수집하되,
    주민등록번호·계좌번호·개별 연봉은 프록시 진입 전 마스킹하여 <b>ClickHouse 평문 유출 0건</b>을 보장합니다.
  </div>
  <div class="kpi-grid">
    <div class="kpi"><div class="k-label">Gateway 수집 모드</div><div class="k-val">{html.escape(gw['gateway_mode'])}</div><div class="k-sub">Ingestion v{html.escape(gw['ingestion_version'])}</div></div>
    <div class="kpi"><div class="k-label">HTTP 헤더 크기</div><div class="k-val">{gw['header_bytes']} B</div><div class="k-sub">&lt; 8 KiB 제한 안전 통과</div></div>
    <div class="kpi"><div class="k-label">반환 Trace ID</div><div class="k-val">{html.escape(gw['returned_trace_id'][:18])}</div><div class="k-sub">Ch.07 Score API 직결</div></div>
    <div class="kpi"><div class="k-label">PII 평문 유출</div><div class="k-val">0 건</div><div class="k-sub">RRN · 계좌 · 전화 · 연봉</div></div>
  </div>
  <div class="card">
    <h3>Langfuse v4 분산 컨테이너 구성 및 역할</h3>
    <table><thead><tr><th>컴포넌트</th><th>엔드포인트</th><th>상태</th><th>역할</th></tr></thead><tbody>{stack_trs}</tbody></table>
  </div>
  <div class="card">
    <h3>수집 전 HR·급여 민감정보(PII) 마스킹 검증</h3>
    <table><thead><tr><th>적재 텍스트 (마스킹 완료)</th><th>탐지 카운트</th><th>평문 유출</th></tr></thead><tbody>{pii_trs}</tbody></table>
  </div>"""

    mermaid = """flowchart LR
  APP["HR/급여 컨테이너"] --> MASK["mask_pii() 필터"]
  MASK -- "OPENAI_BASE_URL + langfuse-* 헤더" --> GW["Langfuse v4 AI Gateway (FULL)"]
  GW --> LLM["vLLM / 상용 LLM"]
  GW --> CH["ClickHouse (Observations)"]
  GW --> PG["External PostgreSQL"]"""

    out = visualizer.save_mermaid_html(
        "ch04_gateway_pii_governance.html",
        "Ch.04 분산 Langfuse v4 · Zero-Code AI Gateway · PII 마스킹 거버넌스",
        mermaid,
        "Part 3 (Langfuse v4) · 코드 0줄 관측성 확보 및 민감 급여정보 비식별화",
        extra_html=extra_html,
    )
    visualizer.render_cli_panel("Ch.04 HTML Saved", str(out))
    return out


if __name__ == "__main__":
    main()

"""Ch.05 - 04: W3C traceparent 하이브리드 병합 & 15.8초 병목 워터폴 HTML 시각화."""

from __future__ import annotations

import html
import importlib
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import visualizer  # noqa: E402

_tp_mod = importlib.import_module("chapters.ch05_otlp_callbacks_and_traceparent.02_hybrid_traceparent_propagation")
_pf_mod = importlib.import_module("chapters.ch05_otlp_callbacks_and_traceparent.03_bottleneck_and_cost_profiler")


def main() -> Path:
    tp = _tp_mod.merge_hybrid_trace(True)
    pf = _pf_mod.profile_trace_bottlenecks()

    span_trs = "".join(
        f"<tr><td>#{s['step']}</td><td><code>{html.escape(s['name'])}</code></td>"
        f"<td>{s['type']}</td><td class='{'bad' if s['latency_ms']>=1400 else 'ok'}'>{s['latency_ms']:,} ms</td>"
        f"<td>{s['input_tokens']:,}</td><td>{html.escape(s['note'])}</td></tr>"
        for s in _pf_mod.SLOW_TRACE_SPANS
    )

    extra_html = f"""
  <div class="callout">
    <b>💡 하이브리드 추적의 힘:</b> W3C <code>traceparent</code>로 AI Gateway와 에이전트 내부 스팬을 단일 Trace(고유 Trace ID={tp['unique_trace_id_count']}개)로 병합하자마자,
    15.81초 지연의 원인이 산식 도구가 아니라 <b>과다 청크(top_k=20)로 인한 컨텍스트 폭증 및 중복 법령 조회</b>였음을 즉시 특정했습니다.
  </div>
  <div class="kpi-grid">
    <div class="kpi"><div class="k-label">고유 Trace ID</div><div class="k-val">{tp['unique_trace_id_count']} (단일 병합)</div><div class="k-sub">총 {tp['total_merged_observations']}개 스팬 연결</div></div>
    <div class="kpi"><div class="k-label">중복 LLM 집계</div><div class="k-val">0 건</div><div class="k-sub">GENERATION 1회만 기록</div></div>
    <div class="kpi"><div class="k-label">지연 시간 단축</div><div class="k-val">-{pf['latency_reduction_pct']}%</div><div class="k-sub">15.81s → 2.10s</div></div>
    <div class="kpi"><div class="k-label">입력 토큰 절감</div><div class="k-val">-{pf['token_reduction_pct']}%</div><div class="k-sub">16,420 → 1,030 tok</div></div>
  </div>
  <div class="card">
    <h3>15.81초 지연 트레이스 스팬별 워터폴 해부 (최적화 전 병목 지점)</h3>
    <table>
      <thead><tr><th>Step</th><th>Span Name</th><th>Type</th><th>Latency</th><th>Input Tokens</th><th>진단 메모</th></tr></thead>
      <tbody>{span_trs}</tbody>
    </table>
  </div>"""

    mermaid = """flowchart LR
  AG["Agent Root Span (trace_id=T1)"] --> RET["Retriever & Tool Spans (OTLP v4)"]
  AG --> SYN["Synthesizer Node (span_id=S4)"]
  SYN -- "traceparent: 00-T1-S4-01" --> GW["Langfuse AI Gateway"]
  GW --> CH["ClickHouse 단일 Trace(T1) 트리 완성"]"""

    out = visualizer.save_mermaid_html(
        "ch05_traceparent_waterfall.html",
        "Ch.05 W3C traceparent 하이브리드 병합 & 15.8초 병목 프로파일링",
        mermaid,
        "Part 3 (Langfuse v4) · 중복 로깅 없는 하이브리드 트레이싱 및 비용·지연 최적화",
        extra_html=extra_html,
    )
    visualizer.render_cli_panel("Ch.05 HTML Saved", str(out))
    return out


if __name__ == "__main__":
    main()

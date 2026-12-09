"""Shared Rich CLI & Interactive HTML (Mermaid / KPI / Table) Visualizer for PayLaw-Guard Book (Ch.01 ~ Ch.12)."""

from __future__ import annotations

import html
from pathlib import Path
from typing import Any, Sequence

ROOT_DIR = Path(__file__).resolve().parent
DATA_VIZ_DIR = ROOT_DIR / "data" / "viz"
DOCS_VIZ_DIR = ROOT_DIR / "docs" / "viz"

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table

    _CONSOLE = Console()
except ImportError:  # pragma: no cover
    _CONSOLE = None
    Panel = None  # type: ignore[assignment]
    Table = None  # type: ignore[assignment]


def ensure_viz_dirs() -> tuple[Path, Path]:
    """Ensure both data/viz and docs/viz exist and return (data_viz, docs_viz)."""
    DATA_VIZ_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_VIZ_DIR.mkdir(parents=True, exist_ok=True)
    return DATA_VIZ_DIR, DOCS_VIZ_DIR


def render_cli_table(title: str, columns: Sequence[str], rows: Sequence[Sequence[Any]]) -> None:
    """Render a colored Rich table in terminal (or plain text fallback)."""
    if _CONSOLE is not None and Table is not None:
        table = Table(title=title, show_header=True, header_style="bold cyan")
        for col in columns:
            table.add_column(str(col))
        for row in rows:
            table.add_row(*[str(c) for c in row])
        _CONSOLE.print(table)
    else:
        print(f"=== {title} ===")
        print(" | ".join(str(c) for c in columns))
        for row in rows:
            print(" | ".join(str(c) for c in row))


def render_cli_panel(title: str, body: str, style: str = "green") -> None:
    """Render a highlighted Rich panel in terminal."""
    if _CONSOLE is not None and Panel is not None:
        _CONSOLE.print(Panel(body, title=title, border_style=style))
    else:
        print(f"[{title}]\n{body}")


def save_html_card(filename: str, title: str, body_html: str, subtitle: str = "") -> Path:
    """Write a self-contained styled educational HTML report to data/viz/ and mirror to docs/viz/."""
    data_viz, docs_viz = ensure_viz_dirs()
    out_path = data_viz / filename
    mirror_path = docs_viz / filename
    sub_html = f'<p class="subtitle">{html.escape(subtitle)}</p>' if subtitle else ""
    doc = f"""<!DOCTYPE html>
<html lang="ko">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <link rel="icon" href="data:," />
  <title>{html.escape(title)}</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{
      font-family: "Pretendard", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      margin: 0;
      padding: 24px 28px 36px;
      background: #0b1120;
      color: #e2e8f0;
      line-height: 1.55;
    }}
    .wrap {{ max-width: 1280px; margin: 0 auto; }}
    h1 {{ color: #38bdf8; margin: 0 0 6px; font-size: 24px; letter-spacing: -0.02em; }}
    h2, h3 {{ color: #f8fafc; margin: 0 0 10px; }}
    .subtitle {{ color: #94a3b8; margin: 0 0 20px; font-size: 14.5px; }}
    .card {{
      background: #131c31;
      border: 1px solid #26344f;
      border-radius: 14px;
      padding: 18px 20px;
      margin-bottom: 16px;
      box-shadow: 0 10px 28px -18px rgba(0, 0, 0, 0.7);
    }}
    .grid-2 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 16px; }}
    .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 12px; margin-bottom: 16px; }}
    .kpi {{
      background: #131c31;
      border: 1px solid #26344f;
      border-radius: 12px;
      padding: 14px 16px;
    }}
    .kpi .k-label {{ font-size: 12px; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.04em; }}
    .kpi .k-val {{ font-size: 20px; font-weight: 800; color: #f8fafc; margin-top: 4px; }}
    .kpi .k-sub {{ font-size: 12px; color: #7dd3fc; margin-top: 2px; }}
    .badge {{
      display: inline-block;
      padding: 3px 10px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 700;
      background: rgba(56, 189, 248, 0.16);
      color: #7dd3fc;
      border: 1px solid rgba(56, 189, 248, 0.35);
    }}
    .badge-ok {{ background: rgba(74, 222, 128, 0.14); color: #4ade80; border-color: rgba(74, 222, 128, 0.38); }}
    .badge-warn {{ background: rgba(251, 191, 36, 0.14); color: #fbbf24; border-color: rgba(251, 191, 36, 0.38); }}
    .badge-bad {{ background: rgba(248, 113, 113, 0.15); color: #f87171; border-color: rgba(248, 113, 113, 0.4); }}
    .callout {{
      background: rgba(16, 185, 129, 0.10);
      border-left: 4px solid #10b981;
      border-radius: 10px;
      padding: 14px 16px;
      margin-bottom: 16px;
      font-size: 14px;
      color: #d1fae5;
    }}
    .callout b {{ color: #6ee7b7; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 8px; font-size: 14px; }}
    th, td {{ border: 1px solid #26344f; padding: 9px 12px; text-align: left; vertical-align: top; }}
    th {{ background: #0f172a; color: #7dd3fc; font-weight: 700; }}
    .ok {{ color: #4ade80; font-weight: 700; }}
    .warn {{ color: #fbbf24; font-weight: 700; }}
    .bad {{ color: #f87171; font-weight: 700; }}
    code {{
      font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
      background: rgba(148, 163, 184, 0.14);
      padding: 2px 6px;
      border-radius: 5px;
      font-size: 0.9em;
      color: #bae6fd;
    }}
    pre {{
      background: #020617;
      border: 1px solid #1e293b;
      padding: 14px 16px;
      border-radius: 10px;
      overflow-x: auto;
      font-family: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 13px;
      line-height: 1.55;
      color: #e2e8f0;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>{html.escape(title)}</h1>
    {sub_html}
    {body_html}
  </div>
</body>
</html>
"""
    out_path.write_text(doc, encoding="utf-8")
    mirror_path.write_text(doc, encoding="utf-8")
    return out_path


def save_mermaid_html(
    filename: str,
    title: str,
    mermaid_code: str,
    note: str = "",
    extra_html: str = "",
) -> Path:
    """Save an interactive Mermaid diagram HTML page with optional explanatory cards."""
    body = f"""
  {extra_html}
  <div class="card">
    <h3>아키텍처 / 상태 전이 다이어그램</h3>
    <p style="color:#94a3b8;font-size:13.5px;margin-top:0">{html.escape(note)}</p>
    <div style="background:#020617;border:1px solid #1e293b;border-radius:10px;padding:16px;overflow-x:auto">
      <pre class="mermaid" style="background:transparent;border:none;padding:0;margin:0">{html.escape(mermaid_code)}</pre>
    </div>
  </div>
  <script type="module">
    import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs';
    mermaid.initialize({{ startOnLoad: false, theme: 'dark' }});
    const renderWhenVisible = () => {{
      if (document.documentElement.clientWidth > 0 && document.documentElement.clientHeight > 0) {{
        mermaid.run({{ querySelector: '.mermaid' }}).catch(() => {{}});
        return true;
      }}
      return false;
    }};
    if (!renderWhenVisible()) {{
      new ResizeObserver((_, obs) => {{ if (renderWhenVisible()) obs.disconnect(); }}).observe(document.documentElement);
    }}
  </script>
"""
    return save_html_card(filename, title, body, subtitle=note)

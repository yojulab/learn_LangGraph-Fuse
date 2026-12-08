"""Ch.06 - 03: 급여일(매월 25일) 트래픽 급증 시 지연 시간·에러율·비용 스파이크 Pulse 이상 탐지기."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import visualizer  # noqa: E402

DAILY_TELEMETRY = [
    {"day": "22일(평일)", "requests": 420, "p95_ms": 1850, "error_rate_pct": 0.4, "cost_usd": 4.2},
    {"day": "23일(평일)", "requests": 450, "p95_ms": 1910, "error_rate_pct": 0.5, "cost_usd": 4.5},
    {"day": "24일(급여전일)", "requests": 890, "p95_ms": 2350, "error_rate_pct": 0.8, "cost_usd": 8.9},
    {"day": "25일(급여일 스파이크)", "requests": 3840, "p95_ms": 6420, "error_rate_pct": 4.7, "cost_usd": 41.8},
    {"day": "26일(오토스케일 안정화)", "requests": 1120, "p95_ms": 1980, "error_rate_pct": 0.3, "cost_usd": 9.1},
]


def detect_pulse_anomalies(
    p95_limit_ms: int = 3500,
    error_limit_pct: float = 2.0,
    daily_cost_limit_usd: float = 25.0,
) -> list[dict[str, Any]]:
    evaluated = []
    for row in DAILY_TELEMETRY:
        alerts: list[str] = []
        if row["p95_ms"] > p95_limit_ms:
            alerts.append(f"LATENCY_SPIKE(p95={row['p95_ms']}ms)")
        if row["error_rate_pct"] > error_limit_pct:
            alerts.append(f"ERROR_SPIKE({row['error_rate_pct']}%)")
        if row["cost_usd"] > daily_cost_limit_usd:
            alerts.append(f"COST_SPIKE(${row['cost_usd']})")
        evaluated.append({**row, "alert_triggered": bool(alerts), "alerts": alerts})
    return evaluated


if __name__ == "__main__":
    pulse = detect_pulse_anomalies()
    visualizer.render_cli_table(
        "[Ch.06-03] Langfuse Pulse 대시보드 급여일(25일) 이상치 탐지 알람 시뮬레이션",
        ["일자", "질의 수", "p95 지연", "에러율", "일 비용", "Pulse 알람 상태"],
        [
            [
                r["day"],
                f"{r['requests']:,}건",
                f"{r['p95_ms']:,}ms",
                f"{r['error_rate_pct']}%",
                f"${r['cost_usd']:.1f}",
                "🚨 " + ", ".join(r["alerts"]) if r["alert_triggered"] else "NORMAL",
            ]
            for r in pulse
        ],
    )

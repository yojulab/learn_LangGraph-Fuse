"""Ch.04 - 01: 분산 Docker Langfuse v4 인프라(Postgres · ClickHouse · Redis · MinIO · Web) 헬스체크."""

from __future__ import annotations

import socket
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import config  # noqa: E402
import visualizer  # noqa: E402


def _tcp_check(host: str, port: int, timeout: float = 0.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def inspect_langfuse_v4_stack() -> list[dict[str, str]]:
    services = [
        ("External PostgreSQL", config.POSTGRES_HOST, config.POSTGRES_PORT, "트랜잭션 메타 · Prompt Management · Checkpointer"),
        ("ClickHouse OLAP", config.CLICKHOUSE_HOST, 8123, "v4 Observations · Scores 고속 컬럼형 분석 (분산 프로필)"),
        ("Redis Queue", config.REDIS_HOST, 6379, "Ingestion 비동기 배치 큐 & 캐시 (분산 프로필)"),
        ("MinIO Object Store", config.MINIO_HOST, 9000 if config.MINIO_HOST != "localhost" else 9090, "대용량 멀티모달/이벤트 페이로드 저장 (분산 프로필)"),
        ("Langfuse Web + AI Gateway", config.LANGFUSE_SERVICE_HOST, config.LANGFUSE_PORT, f"UI & Zero-Code Gateway ({config.LANGFUSE_GATEWAY_MODE})"),
    ]
    report = []
    for name, host, port, role in services:
        up = _tcp_check(host, port)
        report.append(
            {
                "service": name,
                "endpoint": f"{host}:{port}",
                "status": "UP (CONNECTED)" if up else "STANDBY (OFFLINE_READY)",
                "role": role,
            }
        )
    return report


if __name__ == "__main__":
    rows = [[r["service"], r["endpoint"], r["status"], r["role"]] for r in inspect_langfuse_v4_stack()]
    visualizer.render_cli_table(
        "[Ch.04-01] 분산 Docker Langfuse v4 아키텍처 헬스체크",
        ["컴포넌트", "엔드포인트", "연결 상태", "Langfuse v4 아키텍처 역할"],
        rows,
    )

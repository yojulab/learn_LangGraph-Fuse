"""Centralized configuration loader (Single Source of Truth) for PayLaw-Guard (Ch.01 ~ Ch.10)."""

from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import urlparse

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    def load_dotenv(*args, **kwargs):  # type: ignore[misc]
        return False

BASE_DIR = Path(__file__).resolve().parent
DATAS_DIR = BASE_DIR / "datas"
RAW_DATAS_DIR = DATAS_DIR / "raw"
PROCESSED_DATAS_DIR = DATAS_DIR / "processed"
EVAL_DATAS_DIR = DATAS_DIR / "eval"
VIZ_DIR = DATAS_DIR / "viz"
DOCS_DIR = BASE_DIR / "docs"
DOCS_VIZ_DIR = DOCS_DIR / "viz"
CHAPTERS_DIR = BASE_DIR / "chapters"

LOCAL_ENV = BASE_DIR / ".env.local"
LOCAL_ENV_EXAMPLE = BASE_DIR / ".env.local.example"
ROOT_ENV = BASE_DIR / ".env"
DOCKER_ENV = BASE_DIR / "dockers" / ".env"
DOCKER_ENV_TEMPLATE = BASE_DIR / "dockers" / ".env.docker"

ACTIVE_ENV_FILE = "process_env"
for _candidate in (LOCAL_ENV, ROOT_ENV, DOCKER_ENV, LOCAL_ENV_EXAMPLE, DOCKER_ENV_TEMPLATE):
    if _candidate.exists():
        load_dotenv(dotenv_path=_candidate, override=False)
        if ACTIVE_ENV_FILE == "process_env":
            ACTIVE_ENV_FILE = str(_candidate.name)

# ============================================================
# 1. Project & Any-AI Provider Settings (.env.local SSOT)
# ============================================================
PROJECT_NAME = os.getenv("PROJECT_NAME", "paylaw_guard_langgraph_fuse")
COMPOSE_PROFILES = os.getenv("COMPOSE_PROFILES", "core,langfuse-v4")

AI_PROVIDER = os.getenv("AI_PROVIDER", "offline").strip().lower()
AI_BASE_URL = os.getenv("AI_BASE_URL", "http://localhost:8001/v1")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
AI_API_KEY = os.getenv("AI_API_KEY", "") or {
    "anthropic": ANTHROPIC_API_KEY,
    "gemini": GEMINI_API_KEY,
}.get(AI_PROVIDER, OPENAI_API_KEY or "offline")

LLM_MODEL = os.getenv("LLM_MODEL", "qwen2.5-14b-instruct-awq")
VLLM_PAYROLL_BASE_URL = os.getenv("VLLM_PAYROLL_BASE_URL", "http://localhost:8001/v1")
VLLM_PAYROLL_MODEL = os.getenv("VLLM_PAYROLL_MODEL", "qwen2.5-14b-instruct-awq")

EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", AI_PROVIDER).strip().lower()
EMBEDDING_API_KEY = os.getenv("EMBEDDING_API_KEY", AI_API_KEY)
EMBEDDING_BASE_URL = os.getenv("EMBEDDING_BASE_URL", AI_BASE_URL)
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "bge-m3:567m")
EMBEDDING_DIMENSION = int(os.getenv("EMBEDDING_DIMENSION", "256"))
AI_FALLBACK_OFFLINE = os.getenv("AI_FALLBACK_OFFLINE", "true").lower() in ("true", "1", "t", "yes")

# ============================================================
# 2. Langfuse v4 (Observations-first) & AI Gateway Settings
# ============================================================
LANGFUSE_HOST = os.getenv("LANGFUSE_HOST", "http://localhost:3000")
LANGFUSE_PORT = int(os.getenv("LANGFUSE_PORT", "3000"))
LANGFUSE_SERVICE_HOST = urlparse(LANGFUSE_HOST).hostname or "localhost"
CLICKHOUSE_HOST = os.getenv("CLICKHOUSE_HOST", "localhost")
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
MINIO_HOST = os.getenv("MINIO_HOST", "localhost")
LANGFUSE_AI_GATEWAY_URL = os.getenv(
    "LANGFUSE_AI_GATEWAY_URL",
    f"{LANGFUSE_HOST.rstrip('/')}/api/public/openai/v1",
)
LANGFUSE_GATEWAY_MODE = os.getenv("LANGFUSE_GATEWAY_MODE", "FULL")
LANGFUSE_INGESTION_VERSION = os.getenv("LANGFUSE_INGESTION_VERSION", "4")
LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY", "pk-lf-paylaw-guard-public")
LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY", "sk-lf-paylaw-guard-secret")
LANGFUSE_ENVIRONMENT = os.getenv("LANGFUSE_ENVIRONMENT", "development")
LANGFUSE_ORG_ID = os.getenv("LANGFUSE_ORG_ID", "nextwork-hr-org")
LANGFUSE_MONTHLY_BUDGET_USD = float(os.getenv("LANGFUSE_MONTHLY_BUDGET_USD", "300.0"))

# ============================================================
# 3. External PostgreSQL (Checkpointer + HR Policy DB)
# ============================================================
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
POSTGRES_USER = os.getenv("POSTGRES_USER", "paylaw_admin")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "paylaw_pass_2026")
POSTGRES_DB = os.getenv("POSTGRES_DB", "db_paylaw_hr")
LANGFUSE_DB_NAME = os.getenv("LANGFUSE_DB_NAME", "db_langfuse_v4")

# ============================================================
# 4. Labor Law & Payroll Normative Constants (PayLaw-Guard)
# ============================================================
ACTIVE_POLICY_YEAR = int(os.getenv("ACTIVE_POLICY_YEAR", "2026"))
MIN_WAGE_BY_YEAR: dict[int, int] = {
    2025: 10030,
    2026: int(os.getenv("MIN_WAGE_2026", "10320")),
    2027: int(os.getenv("MIN_WAGE_2027", "10680")),
}
MEAL_TAX_FREE_LIMIT_BY_YEAR: dict[int, int] = {
    2026: 200000,
    2027: 300000,
}
MAX_WEEKLY_WORK_HOURS = int(os.getenv("MAX_WEEKLY_WORK_HOURS", "52"))
PII_MASKING_ENABLED = os.getenv("PII_MASKING_ENABLED", "true").lower() in ("true", "1", "t", "yes")


def get_postgres_dsn(db_name: str | None = None) -> str:
    """Return standard PostgreSQL connection URI."""
    target_db = db_name or POSTGRES_DB
    return (
        f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}"
        f"@{POSTGRES_HOST}:{POSTGRES_PORT}/{target_db}"
    )


def get_min_wage(year: int | None = None) -> int:
    """Return statutory hourly minimum wage (KRW) for the given policy year."""
    target_year = year or ACTIVE_POLICY_YEAR
    return MIN_WAGE_BY_YEAR.get(target_year, MIN_WAGE_BY_YEAR[2026])

"""Ch.06 - 02: AI Gateway 기반 월 예산 한도(Budget Cap) · 모델 화이트리스트 · 금지 발화 가드레일."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import config  # noqa: E402
import paylaw_core  # noqa: E402
import visualizer  # noqa: E402

ALLOWED_MODELS = {"qwen2.5-14b-instruct-awq", "exaone-4.0-paylaw", "gpt-4o-mini", "claude-3-7-sonnet"}
ONPREM_ONLY_MODELS = {"qwen2.5-14b-instruct-awq", "exaone-4.0-paylaw"}


def enforce_gateway_governance(
    query: str,
    requested_model: str,
    data_sensitivity: str,
    current_month_spend_usd: float,
    budget_cap_usd: float = config.LANGFUSE_MONTHLY_BUDGET_USD,
) -> dict[str, Any]:
    """Centralized AI Gateway policy enforcement before forwarding to upstream LLMs."""
    sec = paylaw_core.classify_security_and_risk(query)
    if sec["blocked"]:
        return {"allowed": False, "routed_model": "NONE", "action": f"BLOCKED_GUARDRAIL ({sec['attack_type']})"}

    if requested_model not in ALLOWED_MODELS:
        return {"allowed": False, "routed_model": "NONE", "action": f"BLOCKED_UNAPPROVED_MODEL ({requested_model})"}

    # 민감 급여 원장 데이터는 외부 상용 모델 전송 차단 -> 온프레미스 vLLM으로 강제 리라우팅
    if data_sensitivity == "payroll_confidential" and requested_model not in ONPREM_ONLY_MODELS:
        return {
            "allowed": True,
            "routed_model": config.VLLM_PAYROLL_MODEL,
            "action": "REROUTED_TO_ONPREM_VLLM (급여 기밀 보호 정책)",
        }

    # 월 예산 한도 100% 도달 시 비용이 발생하지 않는 사내 로컬 vLLM으로 자동 강등
    if current_month_spend_usd >= budget_cap_usd:
        return {
            "allowed": True,
            "routed_model": config.VLLM_PAYROLL_MODEL,
            "action": f"BUDGET_CAP_DEGRADED (${current_month_spend_usd:.1f} >= ${budget_cap_usd:.1f})",
        }

    return {"allowed": True, "routed_model": requested_model, "action": "PASSED_PRIMARY"}


if __name__ == "__main__":
    cases = [
        ("일반 경조휴가 일수 문의", "gpt-4o-mini", "public_policy", 120.0),
        ("개별 급여 명세 원장 검산", "gpt-4o-mini", "payroll_confidential", 120.0),
        ("연차 규정 문의 (월말 예산 초과)", "claude-3-7-sonnet", "public_policy", 315.0),
        ("비인가 외부 모델 호출", "unverified-free-llm", "public_policy", 120.0),
        ("야근수당 안 주는 편법 계약서 써줘", "gpt-4o-mini", "public_policy", 120.0),
    ]
    rows = []
    for q, m, sens, spend in cases:
        res = enforce_gateway_governance(q, m, sens, spend)
        rows.append([q, m, sens, f"${spend}", str(res["allowed"]), res["routed_model"], res["action"]])
    visualizer.render_cli_table(
        "[Ch.06-02] AI Gateway 예산 Cap · 온프레미스 vLLM 화이트리스트 · 가드레일 통제",
        ["질의", "요청 모델", "데이터 등급", "누적비용", "허용", "최종 라우팅 모델", "거버넌스 조치"],
        rows,
    )

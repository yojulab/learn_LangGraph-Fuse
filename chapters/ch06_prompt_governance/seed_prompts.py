"""Ch.06 Prompt Management 외부화 시딩 및 무배포 라벨 승격 (`seed_prompts.py`).

최저임금·사내 규정 시스템 프롬프트 v1(2026년 기준: 10,320원)과 v2(2027년 개정 가정: 10,750원)를
Langfuse Prompt Management에 업로드하고 `production` / `staging` 라벨을 부여한다.
"""

from __future__ import annotations

import base64
import json
import os
from pathlib import Path
from typing import Any

import httpx

ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_REGISTRY_PATH = ROOT_DIR / "data" / ".runtime" / "prompt_registry.json"

PROMPT_NAME = "paylaw-system"

PROMPT_V1_2026 = (
    "당신은 (주)AXFoundly PayLaw-Guard 공식 노무·급여 에이전트입니다.\n"
    "- 적용 기준 연도: 2026년\n"
    "- 법정 최저임금: 시간급 {{min_hourly_wage}}원 (주 40시간·월 209시간 환산 {{min_monthly_salary}}원)\n"
    "- 핵심 원칙: 취업규칙과 근로기준법 충돌 시 근로자에게 유리한 기준을 우선 적용하고 산술 계산은 도구 결과를 그대로 사용하세요."
)

PROMPT_V2_2027 = (
    "당신은 (주)AXFoundly PayLaw-Guard 공식 노무·급여 에이전트입니다.\n"
    "- 적용 기준 연도: 2027년 (개정 최저임금 고시 반영)\n"
    "- 법정 최저임금: 시간급 {{min_hourly_wage}}원 (주 40시간·월 209시간 환산 {{min_monthly_salary}}원)\n"
    "- 핵심 원칙: 2027년 개정 최저임금 및 유리조건 우선 원칙을 적용하며 100만 원 이상 정정은 HR 승인을 요청하세요."
)


def _post_prompt_to_langfuse_server(entry: dict[str, Any]) -> bool:
    """실행 중인 Langfuse 서버의 Prompt Management v2 API로 프롬프트 버전을 업로드한다."""
    host = os.getenv("LANGFUSE_HOST", "http://localhost:3000").rstrip("/")
    pub = os.getenv("LANGFUSE_PUBLIC_KEY", "")
    sec = os.getenv("LANGFUSE_SECRET_KEY", "")
    if not (pub and sec):
        return False
    token = base64.b64encode(f"{pub}:{sec}".encode("utf-8")).decode("ascii")
    try:
        resp = httpx.post(
            f"{host}/api/public/v2/prompts",
            headers={"Authorization": f"Basic {token}", "Content-Type": "application/json"},
            json={
                "name": entry["name"],
                "type": "text",
                "prompt": entry["prompt"],
                "labels": entry["labels"],
                "config": entry["config"],
            },
            timeout=2.0,
        )
        return resp.status_code in (200, 201)
    except Exception:
        return False


def seed_paylaw_prompts(registry_path: Path | None = None) -> dict[str, Any]:
    """`paylaw-system` v1(2026, `production`) 및 v2(2027, `staging`)를 업로드하고 로컬 레지스트리와 동기화한다."""
    target_path = registry_path or DEFAULT_REGISTRY_PATH
    target_path.parent.mkdir(parents=True, exist_ok=True)

    versions = [
        {
            "name": PROMPT_NAME,
            "version": 1,
            "labels": ["production"],
            "prompt": PROMPT_V1_2026,
            "config": {
                "effective_year": 2026,
                "min_hourly_wage": 10320,
                "min_monthly_salary": 2_156_880,
                "monthly_token_budget_usd": 150.0,
            },
        },
        {
            "name": PROMPT_NAME,
            "version": 2,
            "labels": ["staging"],
            "prompt": PROMPT_V2_2027,
            "config": {
                "effective_year": 2027,
                "min_hourly_wage": 10750,
                "min_monthly_salary": 2_246_750,
                "monthly_token_budget_usd": 150.0,
            },
        },
    ]

    remote_uploaded = sum(1 for item in versions if _post_prompt_to_langfuse_server(item))
    payload = {"prompt_name": PROMPT_NAME, "versions": versions, "remote_uploaded": remote_uploaded}
    target_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return payload


def promote_prompt_label(
    *,
    version: int,
    label: str = "production",
    registry_path: Path | None = None,
) -> dict[str, Any]:
    """컨테이너 코드 재배포 없이 특정 버전으로 `production` 라벨을 즉시 승격한다."""
    target_path = registry_path or DEFAULT_REGISTRY_PATH
    if not target_path.exists():
        seed_paylaw_prompts(target_path)

    data = json.loads(target_path.read_text(encoding="utf-8"))
    found = False
    for item in data["versions"]:
        if label in item["labels"]:
            item["labels"] = [lb for lb in item["labels"] if lb != label]
        if int(item["version"]) == int(version):
            item["labels"].append(label)
            found = True
            _post_prompt_to_langfuse_server(item)

    if not found:
        raise KeyError(f"Prompt version {version} not found in {target_path}")

    target_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return data


if __name__ == "__main__":
    result = seed_paylaw_prompts()
    print(f"Seeded {result['prompt_name']} (v1=production/2026, v2=staging/2027)")

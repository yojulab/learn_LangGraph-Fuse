"""Ch.06 런타임 프롬프트 로더 및 예산 거버넌스 (`prompt_loader.py`).

`langfuse.get_prompt("paylaw-system", label=os.getenv("APP_ENV", "production"))` 계약을 통해
런타임에 프롬프트와 정책 설정(2026 vs 2027 최저임금)을 로드하고 Generation 메타데이터에 연결한다.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import visualizer
from chapters.ch06_prompt_governance.seed_prompts import (
    DEFAULT_REGISTRY_PATH,
    PROMPT_NAME,
    promote_prompt_label,
    seed_paylaw_prompts,
)
from shared.llm_factory import create_chat_model
from shared.payroll_engine import check_minimum_wage


@dataclass
class GovernedPrompt:
    """Langfuse `TextPromptClient`와 호환되는 프롬프트 래퍼."""

    name: str
    version: int
    labels: list[str]
    prompt: str
    config: dict[str, Any]

    def compile(self, **kwargs: Any) -> str:
        rendered = self.prompt
        merged_vars = {**self.config, **kwargs}
        for key, val in merged_vars.items():
            formatted = f"{val:,}" if isinstance(val, int) and key != "effective_year" else str(val)
            rendered = rendered.replace(f"{{{{{key}}}}}", formatted)
        return rendered


class LangfusePromptGovernanceClient:
    """`langfuse.get_prompt(name, label=...)` 호출을 수행하며 오프라인 레지스트리와 자동 폴백 동기화한다."""

    def __init__(self, registry_path: Path | None = None) -> None:
        self.registry_path = registry_path or DEFAULT_REGISTRY_PATH

    def get_prompt(self, name: str = PROMPT_NAME, *, label: str | None = None) -> GovernedPrompt:
        resolved_label = (label or os.getenv("APP_ENV", "production")).strip()

        # 1) 라이브 Langfuse 서버 연결이 활성화된 경우 SDK로 우선 조회
        if os.getenv("PAYLAW_USE_LIVE_LANGFUSE_PROMPT") == "1":
            try:
                from langfuse import Langfuse

                lf = Langfuse(
                    public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
                    secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
                    host=os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
                )
                remote = lf.get_prompt(name, label=resolved_label)
                return GovernedPrompt(
                    name=name,
                    version=int(remote.version),
                    labels=list(getattr(remote, "labels", [resolved_label])),
                    prompt=str(remote.prompt),
                    config=dict(getattr(remote, "config", {})),
                )
            except Exception:
                pass

        # 2) 로컬 동기화 레지스트리에서 label 매칭 조회
        if not self.registry_path.exists():
            seed_paylaw_prompts(self.registry_path)

        data = json.loads(self.registry_path.read_text(encoding="utf-8"))
        for item in data["versions"]:
            if item["name"] == name and resolved_label in item["labels"]:
                return GovernedPrompt(
                    name=item["name"],
                    version=int(item["version"]),
                    labels=list(item["labels"]),
                    prompt=item["prompt"],
                    config=dict(item["config"]),
                )

        # `eval` 또는 `dev` 라벨 요청 시 `production`으로 안전 폴백
        for item in data["versions"]:
            if item["name"] == name and "production" in item["labels"]:
                return GovernedPrompt(
                    name=item["name"],
                    version=int(item["version"]),
                    labels=list(item["labels"]),
                    prompt=item["prompt"],
                    config=dict(item["config"]),
                )
        raise LookupError(f"Prompt '{name}' with label '{resolved_label}' not found")


def evaluate_minimum_wage_with_prompt(
    monthly_salary: int,
    *,
    weekly_hours: float = 40.0,
    label: str | None = None,
    registry_path: Path | None = None,
) -> dict[str, Any]:
    """컨테이너 코드 수정 없이 프롬프트 라벨(`staging` vs `production`)만으로 최저임금 연도 기준을 즉시 전환한다."""
    client = LangfusePromptGovernanceClient(registry_path=registry_path)
    resolved_label = label or os.getenv("APP_ENV", "production")
    governed = client.get_prompt(PROMPT_NAME, label=resolved_label)

    year = int(governed.config["effective_year"])
    mw_result = check_minimum_wage(monthly_salary=monthly_salary, weekly_hours=weekly_hours, year=year)
    compiled_system_prompt = governed.compile()

    llm = create_chat_model()
    ai_msg = llm.invoke(
        f"{compiled_system_prompt}\n\n[산식 검증 결과] {json.dumps(mw_result, ensure_ascii=False)}"
    )

    return {
        "prompt_name": governed.name,
        "prompt_version": governed.version,
        "prompt_label": resolved_label,
        "effective_year": year,
        "legal_min_hourly_wage": mw_result["legal_min_hourly_wage"],
        "legal_min_monthly_salary": mw_result["legal_min_monthly_salary"],
        "is_compliant": mw_result["is_compliant"],
        "shortfall": mw_result["shortfall"],
        "compiled_system_prompt": compiled_system_prompt,
        "generation_metadata": {
            "langfuse_prompt_name": governed.name,
            "langfuse_prompt_version": governed.version,
            "langfuse_prompt_label": resolved_label,
        },
        "answer": str(ai_msg.content),
    }


def main() -> None:
    seed_paylaw_prompts()
    # 월급 2,200,000원: 2026년(2,156,880원)에는 적법(부족액 0원), 2027년(2,246,750원)에는 위반(부족액 46,750원)!
    before_promo = evaluate_minimum_wage_with_prompt(2_200_000, label="production")
    staging_preview = evaluate_minimum_wage_with_prompt(2_200_000, label="staging")
    promote_prompt_label(version=2, label="production")
    after_promo = evaluate_minimum_wage_with_prompt(2_200_000, label="production")
    # 실습 재현성을 위해 기본 상태(v1=production)로 복원
    seed_paylaw_prompts()

    visualizer.render_cli_table(
        "Ch.06 무배포 프롬프트 라벨 승격 검증 (월급 2,200,000원 · 주 40시간)",
        ["시점 / 라벨", "연결 프롬프트 버전", "적용 연도(시급)", "최저 월급 기준", "적법 여부 (부족액)"],
        [
            [
                "승격 전 (production)",
                f"v{before_promo['prompt_version']}",
                f"{before_promo['effective_year']}년 ({before_promo['legal_min_hourly_wage']:,}원)",
                f"{before_promo['legal_min_monthly_salary']:,}원",
                f"{before_promo['is_compliant']} ({before_promo['shortfall']:,}원)",
            ],
            [
                "사전 검증 (staging)",
                f"v{staging_preview['prompt_version']}",
                f"{staging_preview['effective_year']}년 ({staging_preview['legal_min_hourly_wage']:,}원)",
                f"{staging_preview['legal_min_monthly_salary']:,}원",
                f"{staging_preview['is_compliant']} ({staging_preview['shortfall']:,}원)",
            ],
            [
                "v2 승격 후 (production)",
                f"v{after_promo['prompt_version']}",
                f"{after_promo['effective_year']}년 ({after_promo['legal_min_hourly_wage']:,}원)",
                f"{after_promo['legal_min_monthly_salary']:,}원",
                f"{after_promo['is_compliant']} ({after_promo['shortfall']:,}원)",
            ],
        ],
    )
    visualizer.save_mermaid_html(
        "ch06_prompt_governance.html",
        "Ch.06 Langfuse Prompt Management 무배포 라벨 승격 (2026 -> 2027 최저임금)",
        'flowchart LR\n'
        '  S["seed_prompts.py"] --> V1["paylaw-system v1 (2026 · 10,320원)\\nlabel: production"]\n'
        '  S --> V2["paylaw-system v2 (2027 · 10,750원)\\nlabel: staging"]\n'
        '  V2 -- "promote_prompt_label(v2 -> production)\\n코드 수정/재배포 0회" --> P["langfuse.get_prompt(label=APP_ENV)"]\n'
        '  P --> G["Generation (prompt_version=2 자동 연결)"]',
        note="매년 최저임금 고시나 취업규칙이 개정될 때 컨테이너 재빌드 없이 Langfuse 라벨 승격만으로 즉시 기준을 전환하고 감사 이력을 남깁니다.",
    )


if __name__ == "__main__":
    main()

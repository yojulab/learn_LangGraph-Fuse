"""Ch.06 - 01: 2026 -> 2027 최저임금·식대 비과세 개정 대응 무배포 Prompt Management 라벨 승격."""

from __future__ import annotations

import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import visualizer  # noqa: E402


@dataclass
class ManagedPromptVersion:
    name: str
    version: int
    template: str
    config_vars: dict[str, Any]
    labels: set[str] = field(default_factory=set)
    avg_tokens: int = 380


class PolicyPromptRegistry:
    """In-memory mirror of Langfuse Prompt Management supporting zero-downtime label promotion & local fallback."""

    def __init__(self) -> None:
        self._versions: list[ManagedPromptVersion] = [
            ManagedPromptVersion(
                name="paylaw-system-policy",
                version=1,
                template="적용연도 {year}년 | 최저시급 {min_wage:,}원 | 식대 비과세 월 {meal_limit:,}원 기준 검산.",
                config_vars={"year": 2026, "min_wage": 10320, "meal_limit": 200000},
                labels={"production"},
                avg_tokens=620,
            ),
            ManagedPromptVersion(
                name="paylaw-system-policy",
                version=2,
                template="[간결 최적화] {year}년 개정: 최저시급 {min_wage:,}원 · 식대 비과세 월 {meal_limit:,}원 준수.",
                config_vars={"year": 2027, "min_wage": 10680, "meal_limit": 300000},
                labels={"staging", "eval"},
                avg_tokens=310,
            ),
        ]

    def get_prompt(self, name: str, label: str = "production") -> ManagedPromptVersion:
        for pv in reversed(self._versions):
            if pv.name == name and label in pv.labels:
                return pv
        return self._versions[0]

    def promote_to_production(self, name: str, target_version: int) -> None:
        for pv in self._versions:
            if pv.name == name:
                pv.labels.discard("production")
                if pv.version == target_version:
                    pv.labels.add("production")

    def render(self, name: str, label: str = "production") -> tuple[int, str, int]:
        pv = self.get_prompt(name, label=label)
        return pv.version, pv.template.format(**pv.config_vars), pv.avg_tokens


def simulate_2027_policy_promotion() -> dict[str, Any]:
    reg = PolicyPromptRegistry()
    v_before, txt_before, tok_before = reg.render("paylaw-system-policy", label="production")
    reg.promote_to_production("paylaw-system-policy", target_version=2)
    v_after, txt_after, tok_after = reg.render("paylaw-system-policy", label="production")
    return {
        "before_version": v_before,
        "before_rendered": txt_before,
        "before_avg_tokens": tok_before,
        "after_version": v_after,
        "after_rendered": txt_after,
        "after_avg_tokens": tok_after,
        "token_saved_pct": round((1 - tok_after / tok_before) * 100, 1),
    }


if __name__ == "__main__":
    sim = simulate_2027_policy_promotion()
    visualizer.render_cli_table(
        "[Ch.06-01] 코드 배포 0회! Langfuse Prompt 라벨(staging -> production) 승격 시뮬레이션",
        ["구분", "활성 버전", "렌더링된 시스템 정책 프롬프트", "평균 토큰"],
        [
            ["승격 전 (2026년)", f"v{sim['before_version']}", sim["before_rendered"], f"{sim['before_avg_tokens']} tok"],
            ["승격 후 (2027년)", f"v{sim['after_version']}", sim["after_rendered"], f"{sim['after_avg_tokens']} tok (-{sim['token_saved_pct']}%)"],
        ],
    )

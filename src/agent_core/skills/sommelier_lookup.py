"""Black-box wine sommelier lookup skill wrapped from withRAGs/n40."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from agent_core.config import PROJECT_ROOT
from agent_core.skills.base import BaseSkill, SkillResult

DEFAULT_WINE_CSV = PROJECT_ROOT / "datas" / "sample_wine_subset.csv"


class SommelierLookupInput(BaseModel):
    """Input schema for black-box sommelier lookup."""

    dish_flavor: str = Field(..., min_length=1, description="요리의 풍미, 재료 또는 원하는 와인 스타일")
    top_k: int = Field(default=2, ge=1, le=5, description="추천할 와인 리뷰 개수")


class SommelierLookupSkill(BaseSkill):
    """Lightweight black-box wrapper over curated wine subset (replaces heavy RAG indexing)."""

    name = "sommelier_lookup"
    description = "요리 풍미나 키워드에 어울리는 와인 리뷰를 경량 로컬 카탈로그에서 조회합니다."
    intents = ["food", "wine", "sommelier"]
    args_schema = SommelierLookupInput

    def __init__(self, csv_path: Path | None = None) -> None:
        self.csv_path = csv_path or DEFAULT_WINE_CSV

    def run(self, **kwargs: Any) -> SkillResult:
        validated = SommelierLookupInput(**kwargs)
        if not self.csv_path.exists():
            return SkillResult(
                skill_name=self.name,
                success=False,
                source="missing_dataset",
                error=f"Dataset not found: {self.csv_path}",
                data=[],
            )

        keywords = [tok.lower() for tok in validated.dish_flavor.split() if len(tok) > 1]
        scored: list[tuple[int, dict[str, str]]] = []

        with self.csv_path.open("r", encoding="utf-8", errors="replace") as fp:
            reader = csv.DictReader(fp)
            for row in reader:
                text = f"{row.get('title', '')} {row.get('variety', '')} {row.get('description', '')}".lower()
                score = sum(1 for kw in keywords if kw in text)
                scored.append((score, row))

        scored.sort(key=lambda item: item[0], reverse=True)
        top_matches = [
            {
                "title": row.get("title", ""),
                "variety": row.get("variety", ""),
                "country": row.get("country", ""),
                "points": row.get("points", ""),
                "price": row.get("price", ""),
                "description": row.get("description", ""),
                "match_score": score,
            }
            for score, row in scored[: validated.top_k]
        ]

        return SkillResult(
            skill_name=self.name,
            success=True,
            source="local_wine_catalog",
            data={"query": validated.dish_flavor, "matches": top_matches},
        )

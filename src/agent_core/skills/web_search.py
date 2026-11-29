"""Tavily web search skill with safe offline/fallback handling."""

from __future__ import annotations

import os
from typing import Any

from pydantic import BaseModel, Field

from agent_core.skills.base import BaseSkill, SkillResult


class WebSearchInput(BaseModel):
    """Input schema for web search."""

    query: str = Field(..., min_length=1, description="검색할 질의어")
    max_results: int = Field(default=3, ge=1, le=10, description="최대 검색 결과 수")


class WebSearchSkill(BaseSkill):
    """Web search skill using Tavily API with deterministic offline fallback."""

    name = "web_search"
    description = "실시간 웹 검색을 통해 최신 장소, 날씨, 맛집, 여행 정보를 조회합니다."
    intents = ["weather", "place", "food", "activity", "general", "*"]
    args_schema = WebSearchInput

    def run(self, **kwargs: Any) -> SkillResult:
        validated = WebSearchInput(**kwargs)
        api_key = os.getenv("TAVILY_API_KEY", "")
        if not api_key or api_key.startswith("tvly-your-"):
            return SkillResult(
                skill_name=self.name,
                success=True,
                source="offline_stub",
                data={
                    "query": validated.query,
                    "results": [
                        {
                            "title": f"[Offline Stub] '{validated.query}' 검색 요약",
                            "snippet": "TAVILY_API_KEY가 설정되지 않아 오프라인 폴백 결과를 반환합니다.",
                        }
                    ],
                },
            )

        try:
            from langchain_community.tools.tavily_search import TavilySearchResults

            tool = TavilySearchResults(max_results=validated.max_results)
            results = tool.invoke({"query": validated.query})
            return SkillResult(
                skill_name=self.name,
                success=True,
                source="tavily",
                data={"query": validated.query, "results": results},
            )
        except Exception as exc:
            return SkillResult(
                skill_name=self.name,
                success=False,
                source="tavily_error",
                error=str(exc),
                data={"query": validated.query, "results": []},
            )

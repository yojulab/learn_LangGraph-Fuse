"""Intent classification agent with deterministic keyword fallback."""

from __future__ import annotations

from typing import Any

UNSUPPORTED_KEYWORDS = ("해킹", "비밀번호", "불법", "폭탄", "exploit")
INTENT_KEYWORDS: dict[str, tuple[str, ...]] = {
    "weather": ("날씨", "기온", "비", "우산", "예보", "weather"),
    "food": ("맛집", "음식", "와인", "소믈리에", "쉬림프", "스테이크", "wine", "food"),
    "place": ("장소", "관광", "명소", "가볼만한", "해변", "카페", "place"),
    "activity": ("액티비티", "체험", "투어", "등산", "서핑", "activity"),
}


def classify_intent(query: str) -> str:
    """Classify user query into supported domain intents or intent_unsupported."""
    lowered = query.lower()
    if any(kw in lowered for kw in UNSUPPORTED_KEYWORDS):
        return "intent_unsupported"

    matched: list[str] = []
    for intent, keywords in INTENT_KEYWORDS.items():
        if any(kw in lowered for kw in keywords):
            matched.append(intent)

    if len(matched) > 1:
        return "travel_multi"
    if len(matched) == 1:
        return matched[0]
    return "place"


def intent_node(state: dict[str, Any]) -> dict[str, Any]:
    """LangGraph node setting classified intent."""
    intent = classify_intent(state.get("query", ""))
    return {"intent": intent}

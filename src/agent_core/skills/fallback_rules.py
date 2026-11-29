"""Level 3 deterministic rule-based fallback skills (no LLM required)."""

from __future__ import annotations

from agent_core.skills.base import SkillResult

RULE_RESPONSES: dict[str, str] = {
    "weather": "현재 외부 AI/검색 연결이 지연되고 있습니다. 기상청(weather.go.kr) 또는 모바일 날씨 앱에서 최신 예보를 확인해 주세요.",
    "food": "음식/와인 추천 서비스가 일시적으로 안전 모드로 동작 중입니다. 기본 페어링 가이드: 해산물은 화이트 와인(소비뇽 블랑), 육류는 레드 와인(카베르네 소비뇽)을 권장합니다.",
    "place": "장소 검색 서비스가 일시 제한되었습니다. 방문 전 공식 홈페이지 및 영업시간을 확인해 주세요.",
    "activity": "액티비티 추천 서비스가 안전 모드로 전환되었습니다. 현지 관광 안내 센터 정보를 참고해 주세요.",
}


def intent_unsupported_response(user_input: str) -> SkillResult:
    """Return a safe, deterministic response for unsupported intents."""
    return SkillResult(
        skill_name="intent_unsupported",
        success=True,
        source="deterministic_rule",
        data={
            "intent": "intent_unsupported",
            "message": (
                "죄송합니다. 현재 요청하신 작업은 지원 범위를 벗어나거나 안전 정책상 자동 처리할 수 없습니다. "
                "여행(장소/맛집/날씨/액티비티) 또는 와인 페어링 관련 질문을 입력해 주세요."
            ),
            "input_preview": user_input[:80],
        },
    )


def deterministic_fallback_skill(intent: str, user_input: str) -> SkillResult:
    """Level 3 deterministic fallback executed when both Level 1 and Level 2 AI fail."""
    if intent == "intent_unsupported" or intent not in RULE_RESPONSES:
        return intent_unsupported_response(user_input)

    return SkillResult(
        skill_name=f"fallback_rule_{intent}",
        success=True,
        source="deterministic_rule",
        data={
            "intent": intent,
            "message": RULE_RESPONSES[intent],
            "input_preview": user_input[:80],
        },
    )

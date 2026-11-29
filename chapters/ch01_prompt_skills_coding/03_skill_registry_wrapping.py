"""Ch 01-3: withRAGs/n40 n30_sommeliers.py를 블랙박스 BaseSkill로 래핑하는 실습."""

from __future__ import annotations

from agent_core.skills.registry import build_default_registry


def main() -> None:
    registry = build_default_registry()
    print("Registered skills:", registry.list_names())

    wine_skills = registry.for_intent("food")
    print("Skills bound to 'food' intent:", [s.name for s in wine_skills])

    sommelier = registry.get("sommelier_lookup")
    result = sommelier.run(dish_flavor="crisp citrus apple seafood", top_k=2)
    print("Sommelier lookup success:", result.success)
    for match in result.data["matches"]:
        print(f" - {match['title']} ({match['variety']}, score={match['match_score']})")


if __name__ == "__main__":
    main()

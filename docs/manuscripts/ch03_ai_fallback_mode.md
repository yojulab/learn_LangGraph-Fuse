# Ch 03. [핵심 예제] AI 폴백 모드(Fallback Mode) 설계

1. **실무 문제 정의 (Why):** 단일 상용 LLM API 장애나 파싱 실패 시 서비스 전체가 중단됩니다.
2. **아키텍처 도식화 (Design):** `docs/architecture/fallback_3tier.mmd`의 3단계(Primary → Degraded AI → Deterministic Rule) 구조를 적용합니다.
3. **Before → After 코드 전환 (Build):** `ThreeTierFallbackRunner`와 `intent_unsupported_response`를 실습합니다 (`chapters/ch03_ai_fallback_mode/`).
4. **LangFuse 검증 (Verify):** Chaos 테스트에서 각 티어(`level_1_primary`, `level_2_degraded_ai`, `level_3_deterministic`) 전환을 추적합니다.
5. **트러블슈팅 & 체크리스트 (Operate):** `fallback_lite.yaml`은 최소 토큰으로 유지합니다.

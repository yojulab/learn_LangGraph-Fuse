# Ch 08. Supervisor 패턴과 복원력 있는 라우팅

1. **실무 문제 정의 (Why):** 하위 에이전트 중 하나가 실패하면 전체 오케스트레이션이 붕괴할 수 있습니다.
2. **아키텍처 도식화 (Design):** Supervisor 라우팅 + `@node_guard(max_retries=1)` 재시도·폴백 가드를 결합합니다.
3. **Before → After 코드 전환 (Build):** `chapters/ch08_supervisor_resilience/`에서 장애 내성 라우팅을 검증합니다.
4. **LangFuse 검증 (Verify):** 폴백 발동 여부와 에러 트레이스를 확인합니다.
5. **트러블슈팅 & 체크리스트 (Operate):** 재시도 횟수는 유한하게 제한합니다.

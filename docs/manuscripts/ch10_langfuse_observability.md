# Ch 10. LangFuse 관측성·프롬프트 관리·폴백 추적

1. **실무 문제 정의 (Why):** 터미널 `print`만으로는 멀티 에이전트 병목과 토큰 비용, 폴백 비율을 파악할 수 없습니다.
2. **아키텍처 도식화 (Design):** `CallbackHandler`, `PromptLoader`(staging/production), 커스텀 Score 수집기를 연동합니다.
3. **Before → After 코드 전환 (Build):** `chapters/ch10_langfuse_observability/` 3개 스크립트로 Trace, 프롬프트 동기화, 루프/폴백 메트릭을 구현합니다.
4. **LangFuse 검증 (Verify):** Self-Hosted LangFuse(`localhost:3000`)에서 Trace 트리와 Score를 확인합니다.
5. **트러블슈팅 & 체크리스트 (Operate):** LangFuse 장애 시에도 서비스가 중단되지 않도록 로컬 폴백을 유지합니다.

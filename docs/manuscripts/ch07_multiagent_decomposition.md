# Ch 07. 도메인 멀티 에이전트 분해와 스킬 매핑

1. **실무 문제 정의 (Why):** 하나의 거대 프롬프트에 모든 도메인 로직을 넣으면 유지보수와 평가가 어렵습니다.
2. **아키텍처 도식화 (Design):** `intent`, `weather`, `food`, `place`, `activity`, `summary`, `unsupported`로 역할을 분해합니다.
3. **Before → After 코드 전환 (Build):** `chapters/ch07_multiagent_decomposition/`에서 의도별 스킬 바인딩을 실습합니다.
4. **LangFuse 검증 (Verify):** 각 도메인 노드별 실행 시간과 스킬 호출 성공 여부를 추적합니다.
5. **트러블슈팅 & 체크리스트 (Operate):** 비지원 요청은 반드시 `unsupported` 노드로 격리합니다.

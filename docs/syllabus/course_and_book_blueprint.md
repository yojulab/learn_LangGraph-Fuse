# LangChain · LangGraph · LangFuse 실무 에이전트 엔지니어링 마스터 설계서

- **핵심 서사:** `컨텍스트 엔지니어링(LangChain)` → `프롬프트·스킬 코드화 및 3단계 AI 폴백` → `루프 엔지니어링 및 멀티 에이전트(LangGraph)` → `관측·평가·운영(LangFuse)` → `서비스 배포`
- **RAG 최소화 원칙:** 청킹·임베딩·벡터DB 튜닝은 제외하고, `sommelier_lookup` 블랙박스 스킬 1종으로만 인터페이스 수준에서 다룹니다.
- **전 챕터 공통 5단계 서술 템플릿:**
  1. 실무 문제 정의 (Why)
  2. 아키텍처 도식화 (Design)
  3. Before → After 코드 전환 (Build)
  4. LangFuse 검증 (Verify)
  5. 트러블슈팅 & 실무 체크리스트 (Operate)

# Ch 02. [전환 예제] 컨텍스트 엔지니어링 → LangChain

1. **실무 문제 정의 (Why):** 전체 대화 이력과 예시를 f-string으로 결합하면 토큰 폭증과 품질 저하가 발생합니다.
2. **아키텍처 도식화 (Design):** `docs/architecture/context_pipeline.mmd` (Select → Compress → Structure) 파이프라인을 적용합니다.
3. **Before → After 코드 전환 (Build):** `01_before_naive_context.py` 대비 `02_after_lcel_context_pipeline.py`에서 `RunnableParallel` + `trim_messages` + `StructuredCoTResponse`를 구현합니다.
4. **LangFuse 검증 (Verify):** 입력 문자 수 및 토큰 절감률을 비교합니다.
5. **트러블슈팅 & 체크리스트 (Operate):** `max_tokens` 예산을 `.env`의 `AGENT_TOKEN_BUDGET`으로 중앙 관리합니다.

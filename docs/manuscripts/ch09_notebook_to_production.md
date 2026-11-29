# Ch 09. 노트북에서 프로덕션 패키지로 리팩토링

1. **실무 문제 정의 (Why):** `.ipynb` 파일은 CI/CD 테스트, CLI 실행, API 서버 배포에 부적합합니다.
2. **아키텍처 도식화 (Design):** `agents/`, `graphs/`, `run_graph.py`, `app.py` 계층형 패키지로 구조화합니다.
3. **Before → After 코드 전환 (Build):** `chapters/ch09_production_package/`를 구현하고 `tests/integration/test_travel_graph.py`로 검증합니다.
4. **LangFuse 검증 (Verify):** `run_graph.py` 실행 시 `session_id` 기반 Trace가 수집됩니다.
5. **트러블슈팅 & 체크리스트 (Operate):** 핵심 비즈니스 로직은 `src/agent_core`에서 재사용합니다.

# Ch 01. 개발환경 구축과 프롬프트·스킬 코드화

1. **실무 문제 정의 (Why):** 노트북 문자열 하드코딩과 분산된 `requirements.txt`는 팀 협업과 배포를 저해합니다.
2. **아키텍처 도식화 (Design):** 중앙 `Settings`, `PromptLoader`(YAML→`ChatPromptTemplate`), `BaseSkill` 레지스트리 구조를 채택합니다.
3. **Before → After 코드 전환 (Build):** `withRAGs/n40`의 `n30_sommeliers.py`를 `SommelierLookupSkill` 블랙박스 도구로 래핑합니다 (`chapters/ch01_prompt_skills_coding/`).
4. **LangFuse 검증 (Verify):** 원격 프롬프트 미연결 시에도 `local_fallback`으로 무중단 로드됨을 확인합니다.
5. **트러블슈팅 & 체크리스트 (Operate):** `pyproject.toml` 단일 의존성 정책을 유지합니다.

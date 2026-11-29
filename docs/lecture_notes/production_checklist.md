# 프로덕션 배포 전 점검 체크리스트

- [ ] `.env` 파일이 Git 추적에서 제외(`.gitignore`)되었는가?
- [ ] 모든 프롬프트 템플릿에 로컬 YAML 폴백(`src/agent_core/prompts/templates/`)이 존재하는가?
- [ ] `ThreeTierFallbackRunner` 또는 `@node_guard`로 Level 3 결정론적 폴백이 연결되어 있는가?
- [ ] LangGraph 루프에 `max_iterations` 탈출 조건이 명시되어 있는가?
- [ ] `intent_unsupported` 요청이 안전 응답으로 차단되는가?
- [ ] `pytest` 회귀 테스트(`make test`)가 전체 통과하는가?

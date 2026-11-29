# Ch 06. 영속성 메모리와 Human-in-the-Loop 루프

1. **실무 문제 정의 (Why):** 프로세스 재시작 시 대화 상태가 유실되고, 위험한 도구 실행 전 사람 승인이 필요합니다.
2. **아키텍처 도식화 (Design):** `MemorySaver` / SQLite / PostgreSQL Checkpointer와 `interrupt` + `Command(resume=...)` 패턴을 결합합니다.
3. **Before → After 코드 전환 (Build):** `chapters/ch06_memory_and_hitl/` 노트북으로 `thread_id` 상태 복원과 승인 루프를 실습합니다.
4. **LangFuse 검증 (Verify):** 동일 `session_id`/`thread_id`로 연속된 Trace를 확인합니다.
5. **트러블슈팅 & 체크리스트 (Operate):** 프로덕션에서는 `dockers/docker-compose.dev.yml`의 PostgreSQL Checkpointer를 사용합니다.

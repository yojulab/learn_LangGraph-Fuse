# 차시별 강의 계획 및 실습 과제 명세 (11 Chapters)

| 차시 | 챕터 | 실습 경로 | 핵심 과제 |
| :---: | :--- | :--- | :--- |
| 1 | Ch 1. 개발환경·프롬프트·스킬 코드화 | `chapters/ch01_prompt_skills_coding/` | YAML 템플릿 컴파일 및 `sommelier_lookup` 스킬 등록 |
| 2 | Ch 2. 컨텍스트 엔지니어링 → LangChain | `chapters/ch02_context_to_langchain/` | Select + Compress + Structure 파이프라인 구축 |
| 3 | Ch 3. AI 폴백 모드 설계 | `chapters/ch03_ai_fallback_mode/` | Primary → Degraded → Rule 3단계 폴백 검증 |
| 4 | Ch 4. StateGraph 기초와 Tool 루프 | `chapters/ch04_langgraph_basics_tools/` | `ToolNode` 연동 및 노드 단위 스트리밍 |
| 5 | Ch 5. 루프 엔지니어링 → LangGraph | `chapters/ch05_loop_to_langgraph/` | `while` 루프 → Maker-Checker & `Send` API 병렬화 |
| 6 | Ch 6. 영속성 메모리와 HITL | `chapters/ch06_memory_and_hitl/` | Checkpointer 영속화 및 `interrupt` 승인 루프 |
| 7 | Ch 7. 도메인 멀티 에이전트 분해 | `chapters/ch07_multiagent_decomposition/` | 의도별 전문 에이전트 및 스킬 레지스트리 연결 |
| 8 | Ch 8. Supervisor 패턴과 복원력 | `chapters/ch08_supervisor_resilience/` | `node_guard` 기반 재시도 및 폴백 라우팅 |
| 9 | Ch 9. 프로덕션 패키지 리팩토링 | `chapters/ch09_production_package/` | `travel_graph` CLI & FastAPI 패키지화 |
| 10 | Ch 10. LangFuse 관측성·프롬프트 관리 | `chapters/ch10_langfuse_observability/` | CallbackHandler 트레이싱 및 원격/로컬 폴백 |
| 11 | Ch 11. 정량 평가와 서비스 배포 | `chapters/ch11_eval_and_deployment/` | Golden Dataset 자동 평가 + FastAPI SSE + Docker |

# PRD: 신뢰할 수 있는 실무 AI 에이전트 구축과 검증 (`PayLaw-Guard`)

## 1. 목적 및 도메인 정의
- **프로젝트명:** `PayLaw-Guard` (대한민국 근로기준법 · (주)넥스트워크 사내 취업규칙/복지 정책 · 1원 단위 급여/수당 검증형 AI 에이전트)
- **핵심 미션:** "그럴듯한 데모(Vibe Check)"를 넘어 **수치 오류 0% · 강행법규 우선 준수 · PII 무유출 · 레드팀 공격 100% 방어**를 달성하는 엔터프라이즈 AI 에이전트 풀스택을 구축한다.
- **비율 설계 (1 : 2 : 3 : 4):**
  - **Part 1. LangChain (10% · 1장 · 4H · 40p):** 에이전트 멘탈 모델, Any-AI(`vLLM`/상용), 4대 메시지 격리, `RunnableLambda` 산식 분리
  - **Part 2. LangGraph (20% · 2~3장 · 8H · 80p):** 유리조건 우선 ReAct 루프, Supervisor 멀티 에이전트, MCP 법령/HR 연동, HITL `interrupt`
  - **Part 3. Langfuse v4 (30% · 4~6장 · 12H · 120p):** 분산 Docker + AI Gateway(`FULL` 모드), PII 마스킹, OTLP v4 + W3C `traceparent`, 무배포 프롬프트 승격 & 급여일 Pulse
  - **Part 4. 실무 LLM 검증 (40% · 7~10장 · 16H · 160p):** 4단계 검증 피라미드(1원 단위 검산), Observation 경로 평가 & Cohen's Kappa, 50건 골든셋 & HR 레드티밍, CI/CD 배포 차단 게이트

## 2. 타깃 독자 페르소나
1. PoC 챗봇은 만들었지만 운영 단계의 수치 환각·법령 위반·비용 폭증 문제를 해결해야 하는 백엔드·AI 엔지니어
2. 민감 급여 데이터(온프레미스 vLLM)와 법령 추론(상용 LLM + Langfuse AI Gateway)을 하이브리드로 설계하는 기업 AX 담당자
3. 강의 실습 코드(`chapters/ch01~ch10`)와 출판 원고·시각화(`docs/`)를 단일 저장소로 운영하는 강사 및 저자

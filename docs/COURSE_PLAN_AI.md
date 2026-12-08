# [강의·출판 기획안] 신뢰할 수 있는 실무 AI 에이전트 구축과 검증: LangChain · LangGraph · Langfuse 실전 가이드 (`COURSE_PLAN_AI.md`)

> **핵심 콘셉트:** "그럴듯한 데모"를 넘어 **수치 오류·법령 위반·보안 유출이 허용되지 않는 엔터프라이즈 AI 에이전트**를 구축하고, 관찰(Observability)부터 정량 검증(Verification)·지속적 성능 향상(Closed-Loop)까지 완성하는 실무 과정 및 기술서 설계안입니다.
>
> **통합 도메인 프로젝트 (`PayLaw-Guard`):** 대한민국 근로기준법(정부 노동법) · 사내 취업규칙/복지 정책 · 급여/수당 계산을 다루는 **HR·노무·급여 검증형 AI 에이전트**를 1장부터 10장까지 점진적으로 고도화합니다.

## 1. 비율 설계 (1 : 2 : 3 : 4 · 총 40시간 / 400쪽)
- **Part 1. LangChain (10% · 1장 · 4H · 40p):** 에이전트 멘탈 모델, 모델·메시지·프롬프트·`RunnableLambda` 산식 분리
- **Part 2. LangGraph (20% · 2~3장 · 8H · 80p):** 법령-사내규정 충돌 분기(유리조건 우선 원칙), Supervisor 멀티 에이전트, MCP 연동, HITL `interrupt` 승인
- **Part 3. Langfuse v4 (30% · 4~6장 · 12H · 120p):** 분산 Docker + AI Gateway(Zero-Code `FULL` 모드) + PII 마스킹 + OTLP/`traceparent` 병합 + 무배포 프롬프트 거버넌스 & 급여일 Pulse
- **Part 4. 실무 LLM 검증 (40% · 7~10장 · 16H · 160p):** 4단계 검증 피라미드(1원 단위 검산), Observation 경로 평가 & 노무사 Cohen's Kappa 보정, 50건 계층화 골든 데이터셋 & HR 레드티밍, CI/CD 배포 차단 게이트

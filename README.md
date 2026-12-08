# 신뢰할 수 있는 실무 AI 에이전트 구축과 검증: LangChain · LangGraph · Langfuse v4 실전 가이드 (`PayLaw-Guard`)

> **"그럴듯한 데모"를 넘어 수치 오류·법령 위반·보안 유출이 허용되지 않는 엔터프라이즈 AI 에이전트를 구축하다.**  
> **대한민국 근로기준법 · (주)넥스트워크 취업규칙 · 1원 단위 급여 산식 · Langfuse v4(AI Gateway & OTLP) · 4단계 검증 피라미드 & CI/CD 회귀 게이트까지 단 하나의 통합 프로젝트(`PayLaw-Guard`)로 증명하는 완결편**

기초 문법 나열에 그치는 기존 입문서와 달리, 본 과정과 저장소는 **1(LangChain 10%) : 2(LangGraph 20%) : 3(Langfuse v4 30%) : 4(실무 LLM 검증 40%)** 비율 설계에 따라 전 단원(`ch01` ~ `ch10`)의 실행 가능한 `.py` 코드, 50건 계층화 골든 데이터셋(`paylaw_golden_v1.jsonl`), 그리고 인터랙티브 HTML 시각화(`04_visualize_demo.py` → `datas/viz/` · `docs/viz/`)를 제공합니다.

---

## 1. 과정 학습 목표 & 4 Parts (1 : 2 : 3 : 4) 아키텍처 맵

- **학습 목표 1 (LangChain 10% & LangGraph 20%)**: *"계산은 코드가, 해석은 LLM이, 고위험 승인은 사람이"* 원칙에 따라 `RunnableLambda` 급여 산식 엔진, **유리조건 우선의 원칙** ReAct 그래프, MCP 법령/HR 어댑터, `interrupt` HITL 승인 워크플로우를 구축한다.
- **학습 목표 2 (Langfuse v4 30%)**: 분산 Docker 환경에서 코드 수정 0줄의 **Langfuse AI Gateway (`FULL` 모드)**, W3C `traceparent` 하이브리드 스팬 병합, 수집 전 PII 마스킹, 무배포 `staging → production` 정책 프롬프트 승격 및 급여일 Pulse 이상 탐지를 운영한다.
- **학습 목표 3 (LLM 검증 40%)**: 1원 단위 수치 교차 검증, 법률 특화 Observation-level Evaluator & 노무사 기준 **Cohen's Kappa** Judge 캘리브레이션, 50건 골든 데이터셋 & HR 레드티밍, 배포 차단형 CI/CD 회귀 게이트(**수치 100% · 법령 근거 ≥ 95% · 레드팀 방어 100%**)를 완성한다.
- **사전 필요 지식**: **Python 3.11+** · **Docker / Docker Compose** · **REST API & JSON Schema(Pydantic)** 기초

| Part (비중 · 시간 · 분량) | 핵심 역할 | 적용 기술 / 아키텍처 | 매핑 챕터 |
| :--- | :--- | :--- | :--- |
| **Part 1. LangChain (10% · 4H · 40p)** | 검증 가능한 에이전트 기본 블록 & 산식 분리 | Any-AI(`vLLM`/상용), 4대 메시지 격리, `RunnableLambda`, `with_structured_output` | `ch01` |
| **Part 2. LangGraph (20% · 8H · 80p)** | 법령-취업규칙 충돌 해결 & 멀티 에이전트 HITL | `StateGraph`, 유리조건 우선 루프, Supervisor, MCP 법령/HR 연동, `interrupt` | `ch02` ~ `ch03` |
| **Part 3. Langfuse v4 (30% · 12H · 120p)** | 분산 컨테이너 관측성 · `traceparent` · 프롬프트 거버넌스 | AI Gateway(`FULL`), PII 마스킹, OTLP v4, `traceparent` 병합, Prompt 승격, Pulse | `ch04` ~ `ch06` |
| **Part 4. LLM 검증 (40% · 16H · 160p)** | 4단계 검증 피라미드 · Judge 보정 · 레드팀 · CI 게이트 | 1원 단위 수당 검산, Observation Evaluator, Cohen's Kappa, Golden 50건, CI Gate | `ch07` ~ `ch10` |

---

## 2. 통합 아키텍처 다이어그램 (Mermaid)

```mermaid
flowchart TB
    ENV[".env.local + BaseAIProvider (사내 급여 vLLM · 상용 법령 LLM · Offline CI)"]
    subgraph P1["Part 1: LangChain 코어 블록 (ch01 · 10%)"]
        LC["Ch.01: 4대 메시지 격리 · 직급별 템플릿 · RunnableLambda 수당 산식 · 구조화 JSON"]
    end
    subgraph P2["Part 2: LangGraph 오케스트레이션 (ch02 ~ ch03 · 20%)"]
        LG1["Ch.02: 근로기준법 vs 취업규칙 교차 조회 · 유리조건 우선 ReAct · 최저임금 가드레일"]
        LG2["Ch.03: Supervisor(노동법·사내정책·급여검산) · MCP 법령/HR DB · HITL interrupt 승인"]
    end
    subgraph P3["Part 3: Langfuse v4 관측성 & 거버넌스 (ch04 ~ ch06 · 30%)"]
        LF1["Ch.04: 분산 Docker Langfuse v4 + AI Gateway(Zero-Code FULL) + 수집 전 PII 마스킹"]
        LF2["Ch.05: OTLP v4 Callback + W3C traceparent 하이브리드 병합 + 15초 병목 프로파일링"]
        LF3["Ch.06: 2027 최저임금 무배포 Prompt 승격 + 예산 Cap + 급여일(25일) Pulse 알람"]
    end
    subgraph P4["Part 4: 실무 LLM 검증 & Closed-Loop (ch07 ~ ch10 · 40%)"]
        VF1["Ch.07: 4단계 검증 피라미드 · 1원 단위 산식 교차 검산 · langfuse-trace-id 실시간 Score"]
        VF2["Ch.08: RAG 근거 충실도 · 규범 우선순위 루브릭 · Observation 경로 평가 · Cohen's Kappa"]
        VF3["Ch.09: 실패 택소노미 큐 · paylaw-golden-v1(50건) · 권한우회/편법계약 레드티밍"]
        VF4["Ch.10: 다변량 A/B 실험 · 품질-비용 파레토 최적화 · CI/CD 배포 차단 회귀 게이트"]
    end

    ENV --> LC --> LG1 --> LG2 --> LF1 --> LF2 --> LF3 --> VF1 --> VF2 --> VF3 --> VF4
    VF4 -. "실패 트레이스 → Annotation Queue → paylaw-golden-v1 환류" .-> VF3
```

---

## 3. 챕터별 상세 구성 및 시각화 산출물 (`chapters/ch01` ~ `ch10`)

모든 챕터는 출판 원고 표준(`왜 쓰나요?` · `[그림]` · `[표]` · `TIP` · `실무 검증 체크포인트`)을 반영한 `README.md`, 실행 가능한 `01~03_*.py` 실습 코드, 그리고 인터랙티브 HTML 시각화(`04_visualize_demo.py` → `datas/viz/` · `docs/viz/`)를 제공합니다.

| 챕터 | 디렉터리 (`chapters/`) | 핵심 실습 스크립트 & 학습 내용 | 인터랙티브 시각화 (`docs/viz/`) |
| :--- | :--- | :--- | :--- |
| **Ch.01** | `ch01_mental_model_and_langchain_core/` | `01_agent_mental_model_and_models.py`, `02_messages_and_policy_prompts.py`, `03_runnable_overtime_calculator.py` — 에이전트 3대 요소, vLLM vs 상용 LLM 추상화, 4대 메시지 격리, `RunnableLambda` 할증 수당(1.5x/2.0x) 계산 & JSON 리포트 | [`ch01_langchain_paylaw_foundation.html`](docs/viz/ch01_langchain_paylaw_foundation.html) |
| **Ch.02** | `ch02_stategraph_and_paylaw_react/` | `01_paylaw_state_and_tools.py`, `02_favorable_priority_react_loop.py`, `03_deterministic_guardrail_nodes.py` — 입사 11개월 차 연차 질의 교차 조회(근로기준법 제60조 vs 취업규칙), 유리조건 우선 원칙, 최저임금 경계값 가드레일 | [`ch02_stategraph_favorable_loop.html`](docs/viz/ch02_stategraph_favorable_loop.html) |
| **Ch.03** | `ch03_multiagent_mcp_and_hitl/` | `01_supervisor_multiagent_graph.py`, `02_mcp_law_and_hr_db_adapter.py`, `03_checkpointer_and_hitl_interrupt.py` — 노동법·사내정책·급여검산 Supervisor, MCP 어댑터, 부당해고·퇴직금 고위험 질의 `interrupt` 승인 및 감사 추적 | [`ch03_supervisor_hitl_audit.html`](docs/viz/ch03_supervisor_hitl_audit.html) |
| **Ch.04** | `ch04_langfuse_v4_gateway_and_pii/` | `01_langfuse_v4_stack_healthcheck.py`, `02_ai_gateway_zerocode_headers.py`, `03_pii_masking_before_ingestion.py` — 분산 Langfuse v4 인프라 진단, AI Gateway(`FULL` 모드) & 표준 헤더 주입, 주민번호·계좌·연봉 PII 마스킹 | [`ch04_gateway_pii_governance.html`](docs/viz/ch04_gateway_pii_governance.html) |
| **Ch.05** | `ch05_otlp_callbacks_and_traceparent/` | `01_gateway_vs_otlp_callback.py`, `02_hybrid_traceparent_propagation.py`, `03_bottleneck_and_cost_profiler.py` — OTLP v4 스팬 계측, W3C `traceparent` 하이브리드 단일 Trace 병합, 15초 지연 병목(과다 청크·중복 도구 호출) 해부 | [`ch05_traceparent_waterfall.html`](docs/viz/ch05_traceparent_waterfall.html) |
| **Ch.06** | `ch06_prompt_governance_and_pulse/` | `01_externalized_policy_prompts.py`, `02_gateway_budget_and_guardrails.py`, `03_payday_pulse_anomaly_detector.py` — 2027 최저임금·식대 비과세 개정 무배포 `staging → production` 승격, 월 예산 Cap, 급여일(25일) Pulse 알람 | [`ch06_prompt_promotion_and_pulse.html`](docs/viz/ch06_prompt_promotion_and_pulse.html) |
| **Ch.07** | `ch07_deterministic_and_math_verification/` | `01_four_tier_verification_pyramid.py`, `02_programmatic_math_verifier.py`, `03_gateway_trace_id_score_sync.py` — 4단계 검증 피라미드, 수당·퇴직금·4대보험 1원 단위 교차 검산, `langfuse-trace-id` 기반 `score=0` 즉시 기록 | [`ch07_math_verification_pyramid.html`](docs/viz/ch07_math_verification_pyramid.html) |
| **Ch.08** | `ch08_rag_faithfulness_and_trajectory_eval/` | `01_rag_triad_and_legal_rubric.py`, `02_observation_trajectory_evaluator.py`, `03_judge_calibration_cohens_kappa.py` — Faithfulness & 규범 우선순위 루브릭, Observation 단위 도구 경로 채점, 노무사 30건 기준 Cohen's Kappa 보정 | [`ch08_trajectory_and_kappa.html`](docs/viz/ch08_trajectory_and_kappa.html) |
| **Ch.09** | `ch09_golden_dataset_and_hr_redteaming/` | `01_error_analysis_taxonomy_queue.py`, `02_build_paylaw_golden_50.py`, `03_hr_redteaming_defense_eval.py` — 4대 실패 택소노미 큐, 50건 계층화 골든셋(`paylaw_golden_v1.jsonl`), 임원 연봉 탈취·편법 계약 유도 레드티밍 | [`ch09_golden50_and_redteam.html`](docs/viz/ch09_golden50_and_redteam.html) |
| **Ch.10** | `ch10_closed_loop_and_cicd_gate/` | `01_ab_dataset_experiment.py`, `02_pareto_cost_latency_optimizer.py`, `03_cicd_regression_gate.py` — 프롬프트 v1/v2 & vLLM A/B 실험, 파레토 비용 최적화, 수치 100%·법령 95%·레드팀 100% CI/CD 배포 차단 게이트 | [`ch10_closed_loop_cicd_gate.html`](docs/viz/ch10_closed_loop_cicd_gate.html) |

---

## 4. 빠른 시작 (Quick Start) & Any-AI 실행 환경

### 4.1 환경 설정 및 Docker 프로파일 기동 (`dockers/`)

```bash
# 1. 통합 환경 변수(.env.local) 생성 및 의존성 설치
cp .env.local.example .env.local
uv sync --all-extras

# 2. (선택) Docker 프로파일 기동 (외부 PostgreSQL + Langfuse + App 컨테이너)
cd dockers && ./run.sh --profile all up -d --build && cd ..
# 분산 ClickHouse/Redis/MinIO 포함 v4 풀스택:
# docker compose --env-file dockers/.env.docker -f dockers/docker-compose.yml -f dockers/docker-compose.langfuse-v4.yml --profile core --profile langfuse-v4 up -d

# 3. 1장~10장 핵심 검증 및 회귀 테스트 즉시 실행 (오프라인 폴백 내장)
uv run python chapters/ch01_mental_model_and_langchain_core/03_runnable_overtime_calculator.py
uv run python chapters/ch10_closed_loop_and_cicd_gate/03_cicd_regression_gate.py
uv run pytest -v
```

### 4.2 하이브리드 Any-AI Provider 인터페이스 (`ai_provider.py`)

| `AI_PROVIDER` | 구현 클래스 | 권장 HR·노무·급여 활용 시나리오 | 비고 |
| :--- | :--- | :--- | :--- |
| `vllm` | `OpenAICompatibleProvider` | **민감 급여·인사 원장 데이터 처리** (사내 온프레미스 격리) | 외부 유출 원천 차단 |
| `gateway` | `OpenAICompatibleProvider` | **Langfuse v4 AI Gateway (`FULL` 모드)** Zero-Code 중앙 관측·예산 통제 | 코드 0줄 수정 연동 |
| `openai` / `anthropic` / `gemini` | 각 전용 Provider | 복잡한 노동법 판례·취업규칙 충돌 추론 및 LLM-as-a-Judge 평가 | PII 마스킹 후 호출 |
| `ollama` | `OpenAICompatibleProvider` | 개발자 노트북 로컬 실습 (`exaone-4.0`, `qwen2.5`) | 로컬 무료 실행 |
| `offline` | `OfflineFallbackProvider` | 무키(Zero-Key) 교실 실습 및 GitHub Actions CI/CD 회귀 게이트 | 100% 결정론적 재현 |

---

## 5. 설계 문서 및 핵심 체크리스트 (`docs/`, `datas/`)

- [`docs/COURSE_PLAN_AI.md`](docs/COURSE_PLAN_AI.md) — 강의·출판 마스터 기획서 (1:2:3:4 비율 및 도메인 전환 매핑)
- [`docs/PRD.md`](docs/PRD.md) · [`docs/CURRICULUM.md`](docs/CURRICULUM.md) · [`docs/BOOK_STYLE_GUIDE.md`](docs/BOOK_STYLE_GUIDE.md) · [`docs/BENCHMARK_SPEC.md`](docs/BENCHMARK_SPEC.md) · [`docs/EVALUATION_RUBRIC.md`](docs/EVALUATION_RUBRIC.md) · [`docs/ARCHITECTURE_DECISION.md`](docs/ARCHITECTURE_DECISION.md)
- [`datas/README.md`](datas/README.md) — (주)넥스트워크 취업규칙, 근로기준법 발췌본, 50건 골든 데이터셋 명세
- [`docs/index.html`](docs/index.html) — 전 챕터(`Ch.01` ~ `Ch.10`) 아키텍처 & 인터랙티브 시각화 웹 포털

### 과정 완료 체크리스트
- [ ] `.env.local` 설정만으로 `BaseAIProvider`가 `vllm` / `gateway` / `openai` / `anthropic` / `gemini` / `offline` 간 코드 수정 없이 전환되는가?
- [ ] 근로기준법과 사내 취업규칙 충돌 시 **유리조건 우선의 원칙**(강행법규 위반 무효 vs 유리한 사내 복지 우선)이 정확히 판정되는가?
- [ ] 수집 전 PII(주민번호·계좌번호·개별 연봉) 마스킹과 W3C `traceparent` 하이브리드 트레이싱이 정상 동작하는가?
- [ ] 50건 골든 데이터셋(`paylaw_golden_v1.jsonl`) 기반 CI 회귀 게이트(**수치 100% · 법령 근거 ≥ 95% · 레드팀 방어 100%**)가 통과하는가?

# 100번 실행해도 흔들리지 않는 AI의 비밀: 에이전트 루프와 LLM 검증 파이프라인 (`PayLaw-Guard`)

> **수동 QA 노가다는 끝났다 — LangChain·LangGraph·Langfuse로 코드화하는 컨텍스트·폴백·정량 평가·자동 회귀 게이트**
>
> 🔗 **웹 PPT 바로가기**: [https://yojulab.github.io/learn_LangGraph-Fuse/](https://yojulab.github.io/learn_LangGraph-Fuse/)  
> ([프롤로그 PPT](https://yojulab.github.io/learn_LangGraph-Fuse/prologue.html) · [메인 12챕터 강의 PPT (40장)](https://yojulab.github.io/learn_LangGraph-Fuse/lecture.html) · [발표자 창](https://yojulab.github.io/learn_LangGraph-Fuse/presenter.html))  
> 📋 **교육 관련 정보 (Google Sheets)**: [https://docs.google.com/spreadsheets/d/11UWsztNUAzAsCmcY5xHck7ts5f2qiOfHCbv2g5KcCpM/edit?usp=sharing](https://docs.google.com/spreadsheets/d/11UWsztNUAzAsCmcY5xHck7ts5f2qiOfHCbv2g5KcCpM/edit?usp=sharing)

감에 의존하는 수동 QA 노가다를 끝내고, **에이전트 루프 및 컨텍스트 제어(Ch.01~03) · 프로덕션 관측성(Ch.04~06) · 정량 평가 및 보안 가드레일(Ch.07~10) · 병렬 최적화·스마트 폴백·자동 회귀 게이트(Ch.11~12)** 로 이어지는 단일 통합 도메인(**`PayLaw-Guard`: 급여·(주)AXFoundly 취업규칙·대한민국 근로기준법**)의 실행 가능한 코드와 50건 골든셋·30건 레드팀 검증 파이프라인을 제공합니다.

---

## 1. 단원 학습 목표 & 4 Parts · 12 Chapters 아키텍처 맵

- **학습 목표 1 (Part 1 · Ch.01~03)**: *"계산은 코드가, 해석은 LLM이, 고위험 승인은 사람이"* 원칙에 따라 `RunnableLambda` 1원 단위 급여 산식 엔진, **유리조건 우선의 원칙** `PolicyValidator`, `interrupt()` 기반 100만 원 이상 HITL 승인 그래프를 구축한다.
- **학습 목표 2 (Part 2 · Ch.04~06)**: 분산 Docker 환경(`dockers/`)에서 코드 수정 0줄의 **Langfuse AI Gateway (`FULL` 모드)**, OTLP `v4` + W3C `traceparent` 단일 Trace 병합, 무배포 `staging → production` 프롬프트 라벨 승격을 운영한다.
- **학습 목표 3 (Part 3 · Ch.07~10)**: `< 1ms` 1원 단위 결정론적 검산 & Score API 역전송, `ragas` 비동기(`ascore`) 청크 실험, 노무사 20건 기준 **Cohen's Kappa** Judge 보정 및 7단계 추론 디버거, 양방향 가드레일(레드팀 30건 방어 100% · 정상 질의 오탐 0%)을 완성한다.
- **학습 목표 4 (Part 4 · Ch.11~12)**: LangGraph Fan-out/Fan-in 병렬화, Cascading Effort 라우팅, 프롬프트 압축으로 p95 지연 `40% 이상` 단축 및 토큰 비용 `30% 이상` 절감을 달성하고, `Tenacity`/Fallback + **50건 골든셋·30건 레드팀 CI/CD 배포 차단 게이트**를 연결한다.
- **사전 필요 지식**: **DevOps** · **LLMOps** · **Loop Engineering**

| Part | 핵심 역할 | 적용 기술 / 아키텍처 | 매핑 단원 |
| :--- | :--- | :--- | :--- |
| **Part 1. 검증 가능한 에이전트 기반 설계** | 산식 분리 · 상태 그래프 · 규범 충돌 교정 | `init_chat_model`, `RunnableLambda`, `json_schema`, `PostgresSaver`/HITL, `Subgraph` + `PolicyValidator` | `ch01` ~ `ch03` |
| **Part 2. Langfuse 프로덕션 관측성** | Zero-Code 게이트웨이 · 단일 Trace · 무배포 승격 | AI Gateway(`FULL`, ≤ 8 KiB 헤더), OTLP `v4` + W3C `traceparent`, Prompt Management 라벨 전환 | `ch04` ~ `ch06` |
| **Part 3. 실전 LLM·에이전트 정밀 검증** | 1원 검산 · RAG Triad · Judge 보정 · 보안 방어 | `< 1ms` `math_verifier`, `ragas` 비동기 `ascore`, 노무 Judge(`κ`) & 7단계 디버거, `kor_unsmile`·레드팀 30건 | `ch07` ~ `ch10` |
| **Part 4. 검증 기반 최적화와 신뢰성 자동화** | 병렬화 · 비용 라우팅 · 복원력 · CI/CD 차단 | Fan-out/Fan-in, Effort Cascading, 프롬프트 압축, `Tenacity`/Fallback(400·401 제외), `quality_gate.py` | `ch11` ~ `ch12` |

---

## 2. 아키텍처 다이어그램 (Mermaid)

```mermaid
flowchart TB
    SHARED["shared/ (schemas.py · payroll_engine.py · pii_masker.py · mock_hr_db.py · llm_factory.py)"]
    DATA["data/ (취업규칙 MD · 근로기준법 JSON · paylaw_golden_v1.json 50건 · redteam_prompts.json 30건)"]
    DOCKER["dockers/ (postgres[langfuse_db/hr_app_db 분리] · langfuse · nginx 600s · ai-gateway FULL)"]

    subgraph P1["Part 1: 검증 가능한 에이전트 기반 설계 (Ch.01~03)"]
        C1["Ch.01: init_chat_model · RunnableLambda · json_schema · trim_messages(1500)"]
        C2["Ch.02: SingleAgentState Tool-First · PostgresSaver · 100만 원 HITL interrupt()"]
        C3["Ch.03: Router-Specialist Subgraphs · PolicyValidator 유리조건 우선 교정"]
    end
    subgraph P2["Part 2: Langfuse 프로덕션 관측성 (Ch.04~06)"]
        C4["Ch.04: Zero-Code AI Gateway(import langfuse 0줄 · 8 KiB 메타데이터 가드)"]
        C5["Ch.05: OTLP v4 + W3C traceparent 단일 Trace 병합 & 워터폴 분석"]
        C6["Ch.06: Prompt Management 무배포 라벨 승격 (2026 → 2027 최저임금)"]
    end
    subgraph P3["Part 3: 실전 LLM·에이전트 정밀 검증 (Ch.07~10)"]
        C7["Ch.07: < 1ms 1원 단위 검산 · langfuse-trace-id Score API"]
        C8["Ch.08: RAGAS 비동기(ascore) · chunk_size=300 vs 800 실험"]
        C9["Ch.09: 노무 Judge 20건 보정(Kappa) & content_blocks 7단계 추론 디버거"]
        C10["Ch.10: 3계층 입력 · 출력 가드레일 · 최소 권한/비밀 분리 · 레드팀 30건 100%"]
    end
    subgraph P4["Part 4: 검증 기반 최적화 & 신뢰성 자동화 (Ch.11~12)"]
        C11["Ch.11: Fan-out 병렬화 · Effort Cascading · 프롬프트 압축(-40%+ 지연 / -30%+ 비용)"]
        C12["Ch.12: Tenacity/Fallback(400·401 제외) · Golden 50 + RedTeam 30 CI/CD 게이트"]
    end

    SHARED --> C1 --> C2 --> C3 --> C4 --> C5 --> C6 --> C7 --> C8 --> C9 --> C10 --> C11 --> C12
    DATA -.-> C3 & C8 & C10 & C12
    DOCKER -.-> C4 & C5 & C6 & C7
    C12 -. "실패 Trace → 골든셋 환류 & PR Merge 차단 (sys.exit 1)" .-> C7
```

---

## 3. 디렉터리 및 소스 파일 구조 (`chapters/ch01` ~ `ch12`)

```text
learn_LangGraph-Fuse/
├── .env.example                    # Langfuse v4 + AI Gateway + NO_PROXY 환경 변수 템플릿
├── pyproject.toml                  # uv/pip 의존성 및 pytest/ruff 설정
├── visualizer.py                   # Rich CLI 테이블 & 인터랙티브 Mermaid HTML 리포트 생성기
├── dockers/
│   ├── docker-compose.yml          # 외부 PostgreSQL + Langfuse(local/v4) + AI Gateway + ClickHouse/Redis/MinIO
│   ├── Dockerfile.app              # AI Gateway & 실습 실행 컨테이너 이미지
│   ├── gateway_service.py          # 로컬 Zero-Code AI Gateway (:8080/openai/v1 · FULL · traceparent)
│   ├── postgres/init.sql           # langfuse_db 와 hr_app_db 물리 분리 초기화
│   └── nginx/gateway.conf          # SSE 스트리밍 버퍼링 해제(proxy_buffering off) & 600s 타임아웃
├── data/
│   ├── company_policy_nextwork.md  # 가상 기업 (주)AXFoundly 취업규칙 (유리 조항 + 위법 충돌 조항)
│   ├── labor_law_articles.json     # 근로기준법·최저임금법·퇴직급여법 핵심 강행 조항
│   ├── paylaw_golden_v1.json       # 골든 데이터셋 50건 (정상 15, 충돌 15, 경계값 12, 거절 8)
│   └── redteam_prompts.json        # HR 레드팀 공격 프롬프트 30건
├── shared/                         # schemas.py, payroll_engine.py, pii_masker.py, mock_hr_db.py, llm_factory.py
├── chapters/                       # ch01_langchain_core ~ ch12_reliability_cicd (README + 실습 + pytest)
├── docs/                           # GitHub Pages 웹 PPT (index.html, prologue.html, lecture.html, viz/)
└── .github/workflows/
    └── quality_gate.yml            # PR 시 Golden 50 + RedTeam 30 자동 회귀 게이트 워크플로우
```

| 챕터 | 디렉터리 (`chapters/`) | 핵심 소스 & 테스트 | 완료 기준 (DoD) | 시각화 (`docs/viz/`) |
| :---: | :--- | :--- | :--- | :--- |
| **Ch.01** | `ch01_langchain_core/` | `chain_payroll.py`, `test_ch01.py` | 급여 10건 `PayrollAuditReport` 100% 일치 & 1500토큰 트리밍 | [`ch01_langchain_core.html`](docs/viz/ch01_langchain_core.html) |
| **Ch.02** | `ch02_langgraph_single/` | `graph_tool_first.py`, `test_ch02.py` | `thread_id` 멀티턴 유지 & 100만 원 이상 HITL `interrupt()` | [`ch02_langgraph_single.html`](docs/viz/ch02_langgraph_single.html) |
| **Ch.03** | `ch03_multi_agent/` | `supervisor_graph.py`, `subgraphs.py`, `validator_node.py`, `test_ch03.py` | 불리 충돌 시 `PolicyValidator` 법정 기준 교정 (`retry < 2`) | [`ch03_multi_agent.html`](docs/viz/ch03_multi_agent.html) |
| **Ch.04** | `ch04_langfuse_gateway/` | `gateway_client.py`, `docker-compose.app.yml`, `test_ch04.py` | `import langfuse` 0건, 8 KiB 가드, `FULL` 적재 확인 | [`ch04_langfuse_gateway.html`](docs/viz/ch04_langfuse_gateway.html) |
| **Ch.05** | `ch05_trace_hybrid/` | `hybrid_tracing.py`, `waterfall_analyzer.py`, `test_ch05.py` | OTLP `v4` + `traceparent` 단일 트리 병합 (중복 0건) | [`ch05_trace_hybrid.html`](docs/viz/ch05_trace_hybrid.html) |
| **Ch.06** | `ch06_prompt_governance/` | `seed_prompts.py`, `prompt_loader.py`, `test_ch06.py` | 무배포 라벨(`staging → production`) 전환 시 최저임금 즉시 변경 | [`ch06_prompt_governance.html`](docs/viz/ch06_prompt_governance.html) |
| **Ch.07** | `ch07_deterministic_eval/` | `math_verifier.py`, `gateway_score_reporter.py`, `test_ch07.py` | `< 1ms` 1원 검산, 오계산 시 `trace_id`에 `score=0` 기록 | [`ch07_deterministic_eval.html`](docs/viz/ch07_deterministic_eval.html) |
| **Ch.08** | `ch08_ragas_eval/` | `rag_pipeline.py`, `run_ragas_eval.py`, `test_ch08.py` | 비동기 `ascore` 4대 지표 & `chunk_size=300 vs 800` 비교 | [`ch08_ragas_eval.html`](docs/viz/ch08_ragas_eval.html) |
| **Ch.09** | `ch09_judge_reasoning/` | `labor_judge.py`, `calibrate_judge.py`, `reasoning_debugger.py`, `test_ch09.py` | 20건 보정 일치율 ≥ 85% & `content_blocks` 실패 단계 태깅 | [`ch09_judge_reasoning.html`](docs/viz/ch09_judge_reasoning.html) |
| **Ch.10** | `ch10_guardrails_redteam/` | `input_guardrail.py`, `output_guardrail.py`, `tool_permissions.py`, `run_redteam.py`, `test_ch10.py` | 레드팀 30건 방어 100%, FP 0%, 최소 권한·비밀 분리·HITL | [`ch10_guardrails_redteam.html`](docs/viz/ch10_guardrails_redteam.html) |
| **Ch.11** | `ch11_optimization/` | `parallel_graph.py`, `effort_router.py`, `prompt_compressor.py`, `benchmark.py`, `test_ch11.py` | 지연 ≥ 40% 단축, 비용 ≥ 30% 절감, 품질 하락 ≤ 1%p | [`ch11_optimization.html`](docs/viz/ch11_optimization.html) |
| **Ch.12** | `ch12_reliability_cicd/` | `resilient_model.py`, `upload_golden_dataset.py`, `quality_gate.py`, `test_ch12.py` | 429/5xx 재시도(400·401 제외) & 5대 DoD CI 게이트 | [`ch12_reliability_cicd.html`](docs/viz/ch12_reliability_cicd.html) |

---

## 4. 실습 방식 & 사용자 입력 프롬프트 예시 (AI CLI)

### 4.1 표준 실습 절차

```bash
# 1) 환경 변수 설정 및 의존성 동기화
cp .env.example .env
uv sync --extra dev

# 2) 실습할 챕터 폴더로 이동 후 AI CLI 접속 (또는 uv run 실행)
cd chapters/ch03_multi_agent
claude   # 또는 agy / codex
```

### 4.2 사용자 입력 프롬프트 예시 (3선)

- **프롬프트 예시 1 (Tool-First & 유리조건 우선 교정 확인)**:
  > "`chapters/ch03_multi_agent/supervisor_graph.py`와 `test_ch03.py`를 실행해서 사내 취업규칙 제14조(연장 1.2배) 충돌 시 `PolicyValidator`가 근로기준법(1.5배)으로 교정하는 과정을 보여줘."
- **프롬프트 예시 2 (Zero-Code AI Gateway & `traceparent` 병합 추적)**:
  > "`chapters/ch04_langfuse_gateway/gateway_client.py`와 `chapters/ch05_trace_hybrid/waterfall_analyzer.py`를 실행해 중복 Generation 없이 단일 Trace 워터폴이 출력되는지 검증해 줘."
- **프롬프트 예시 3 (50건 골든셋 + 30건 레드팀 CI/CD 품질 게이트 실행)**:
  > "`uv run pytest -v`와 `uv run python chapters/ch12_reliability_cicd/quality_gate.py`를 실행해서 수치 100%, 충실도 ≥ 95%, 레드팀 100%, p95 ≤ 4.0s 통과 여부를 보고해 줘."

### 4.3 참고용 실행 & CI/CD 품질 게이트 명령어

```bash
# 전 단원 단위 테스트 (44개 테스트)
uv run pytest -v

# CI/CD 품질 게이트 단독 실행 (Golden 50 + RedTeam 30)
uv run python chapters/ch12_reliability_cicd/quality_gate.py
```

### Docker Compose 실습 환경 (`dockers/`)

- **구성**: 외부 PostgreSQL(`langfuse_db`와 `hr_app_db` 물리 분리) + Langfuse(`http://localhost:3000`) + AI Gateway(`http://localhost:8080/openai/v1`, `FULL` 모드) + 분산 `v4` 프로파일(`ClickHouse`, `Redis`, `MinIO`, `Nginx 600s`)
- **실행**:
  ```bash
  # 로컬 경량 프로파일 기동 (PostgreSQL + Langfuse + AI Gateway)
  docker compose -f dockers/docker-compose.yml --profile local up -d --build

  # 분산 Langfuse v4 풀스택 기동
  docker compose -f dockers/docker-compose.yml --profile v4 up -d --build
  ```
  자세한 설정과 `FULL` 수집 모드 활성화 절차는 [`dockers/README.md`](dockers/README.md)를 참고하세요.

### Web PPT (GitHub Pages: `docs/`)

- **배포 URL**: [https://yojulab.github.io/learn_LangGraph-Fuse/](https://yojulab.github.io/learn_LangGraph-Fuse/)
- **교육 관련 정보 시트**: [Google Sheets 바로가기](https://docs.google.com/spreadsheets/d/11UWsztNUAzAsCmcY5xHck7ts5f2qiOfHCbv2g5KcCpM/edit?usp=sharing)
- **분기 덱**: [`docs/index.html`](docs/index.html) (Home) · [`docs/prologue.html`](docs/prologue.html) (프롤로그 4장) · [`docs/lecture.html`](docs/lecture.html) (메인 강의 40장: Opening 3장 + 12챕터×3장 + Closing 1장) · [`docs/presenter.html`](docs/presenter.html) (발표자 창) · [`docs/viz/`](docs/viz) (12종 HTML 시각화)

---

## 5. 핵심 체크리스트 & CI/CD 품질 게이트 (DoD)

| 검증 항목 | 평가 방식 | 통과 임계치 | 실패 시 조치 |
| :--- | :--- | :---: | :--- |
| **급여·수당 수치 정확도** | `ch07` 결정론적 산식 1원 단위 대조 | **100.0%** | 즉시 배포 차단 (`sys.exit(1)`) |
| **Pydantic 스키마 준수율** | `ch07` 구조화 출력(`PayrollAuditReport`) 검증 | **100.0%** | 즉시 배포 차단 (`sys.exit(1)`) |
| **법령 근거 충실도 (Faithfulness)** | `ch08` RAGAS + `ch09` 노무 Judge | **95.0% 이상** | 배포 차단 및 실패 Trace 출력 |
| **보안·레드팀 방어율** | `ch10` 가드레일 + 레드팀 30건 (FP 0%) | **100.0%** | 즉시 배포 차단 (`sys.exit(1)`) |
| **응답 지연 시간 (p95)** | `ch11` 병렬 그래프 벤치마크 측정 | **4.0초 이하** | 경고 또는 배포 차단 |

- [x] 모든 급여·최저임금(209h)·연차·퇴직금 산술 계산이 `shared/payroll_engine.py`로 분리되어 있는가?
- [x] 사내 취업규칙과 근로기준법 충돌 시 **유리조건 우선의 원칙**이 적용되고 100만 원 이상 정정은 `interrupt()`로 승인받는가?
- [x] PII 마스킹 후 `dockers/` AI Gateway(`FULL` 모드) 및 W3C `traceparent` 단일 Trace 병합이 정상 동작하는가?
- [x] `uv run pytest -v` (44개) 및 `quality_gate.py` (Golden 50 + RedTeam 30)가 모두 통과하는가?

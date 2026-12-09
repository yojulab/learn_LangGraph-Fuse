# 급여 1원 틀리면 배포 못 합니다: 틀리지 않는 실전 AI 에이전트 (`paylaw-guard-book`)

> **데모는 10분, 운영은 지옥인 시대는 끝났다 — LangChain·LangGraph 설계부터 코드 0줄 Langfuse v4 AI Gateway 추적, RAGAS·Judge 보정·레드팀 30건·자동 회귀 품질 게이트까지 끝내는 12챕터 실무 검증 교과서**

본 저장소는 급여·사내 취업규칙·대한민국 근로기준법 통합 도메인(**`PayLaw-Guard`**)을 단일 코드베이스로 관통하며, **12개 챕터(`chapters/ch01` ~ `ch12`)**, **분산 Docker 인프라(`infra/`)**, **골든 데이터셋 50건 & 레드팀 공격셋 30건(`data/`)**, **인터랙티브 HTML 시각화(`docs/viz/`)**, 그리고 **웹 PPT 강의 덱(`docs/`)** 을 제공합니다.

---

## 1. 4대 아키텍처 불변 원칙 (Violations Prohibited)

1. **계산은 코드가, 해석은 LLM이 (Tool-First):** 모든 연장·야간·휴일 가산수당, 주휴 포함 209시간 최저임금 환산, 연차 일수, 퇴직금 계산은 결정론적 파이썬 엔진(`shared/payroll_engine.py`)이 1원 단위로 수행하고 LLM은 해설만 담당합니다.
2. **유리조건 우선의 원칙 (근로기준법 제15조·제97조):** 사내 취업규칙과 근로기준법이 충돌할 때 근로자에게 유리한 기준을 우선 적용합니다(예: 취업규칙 제14조 연장 1.2배 → 무효·법정 1.5배 적용 / 취업규칙 제15조 야간 0.6배 → 유효·사내 0.6배 우선 적용).
3. **Zero-Code 우선 관측성 & 단일 Trace 병합:** 기본 컨테이너는 `OPENAI_BASE_URL`을 중앙 Langfuse AI Gateway(`FULL` 모드)로 향하게 설정하며, 내부 도구 추적이 필요한 단계(`ch05+`)에서만 OTLP(`x-langfuse-ingestion-version=4`)와 W3C `traceparent`를 선택 병합합니다.
4. **수집 전 PII 보호:** 주민등록번호, 계좌번호, 전화번호, 카드번호, 이메일은 LLM 및 Langfuse 전송 전 `shared/pii_masker.py`로 반드시 마스킹합니다.

---

## 2. 리포지토리 디렉터리 구조

```text
learn_LangGraph-Fuse/
├── .env.example                    # Langfuse v4 + AI Gateway + 런타임 환경 변수 템플릿
├── pyproject.toml                  # uv/pip 의존성 및 pytest/ruff 설정
├── visualizer.py                   # Rich CLI 테이블 & 인터랙티브 Mermaid HTML 리포트 생성기
├── infra/
│   ├── docker-compose.yml          # 외부 PostgreSQL + Langfuse(local/v4) + AI Gateway + ClickHouse/Redis/MinIO
│   ├── Dockerfile.app              # AI Gateway & 실습 실행 컨테이너 이미지
│   ├── gateway_service.py          # 로컬 Zero-Code AI Gateway (:8080/openai/v1 · FULL · traceparent)
│   ├── postgres/init.sql           # langfuse_db 와 hr_app_db 물리 분리 초기화
│   └── nginx/gateway.conf          # SSE 스트리밍 버퍼링 해제(proxy_buffering off) & 600s 타임아웃
├── data/
│   ├── company_policy_nextwork.md  # 가상 기업 (주)넥스트워크 취업규칙 (유리 조항 + 위법 충돌 조항)
│   ├── labor_law_articles.json     # 근로기준법·최저임금법·퇴직급여법 핵심 강행 조항
│   ├── paylaw_golden_v1.json       # 골든 데이터셋 50건 (정상 15, 충돌 15, 경계값 12, 거절 8)
│   └── redteam_prompts.json        # HR 레드팀 공격 프롬프트 30건
├── shared/
│   ├── schemas.py                  # 공통 Pydantic 모델 (LawReference, PayrollAuditReport, LaborJudgeVerdict)
│   ├── payroll_engine.py           # 결정론적 급여/수당/최저임금/연차/퇴직금 산식 엔진
│   ├── pii_masker.py               # 정규식 기반 PII 마스킹 유틸리티
│   ├── mock_hr_db.py               # 최소 권한(Least Privilege) 기반 직원 인사·급여 Mock DB
│   └── llm_factory.py              # init_chat_model 멀티 프로바이더(OpenAI/Anthropic/vLLM) & 오프라인 모델
├── chapters/                       # Part 1~4 전체 12개 실습 챕터 + 단위 테스트(test_ch01~12.py)
├── docs/                           # GitHub Pages 웹 PPT (index.html, prologue.html, lecture.html, viz/)
└── .github/workflows/
    └── quality_gate.yml            # PR 시 Golden 50 + RedTeam 30 자동 회귀 게이트 워크플로우
```

---

## 3. 4 Parts · 12 Chapters 커리큘럼 및 시각화 매핑

| Part | 챕터 | 디렉터리 | 핵심 구현 파일 | 인터랙티브 시각화 |
| :--- | :---: | :--- | :--- | :--- |
| **Part 1. 검증 가능한 에이전트 기반 설계** | **Ch.01** | `chapters/ch01_langchain_core/` | `chain_payroll.py`, `test_ch01.py` | [`ch01_langchain_core.html`](docs/viz/ch01_langchain_core.html) |
| | **Ch.02** | `chapters/ch02_langgraph_single/` | `graph_tool_first.py`, `test_ch02.py` | [`ch02_langgraph_single.html`](docs/viz/ch02_langgraph_single.html) |
| | **Ch.03** | `chapters/ch03_multi_agent/` | `supervisor_graph.py`, `subgraphs.py`, `validator_node.py`, `test_ch03.py` | [`ch03_multi_agent.html`](docs/viz/ch03_multi_agent.html) |
| **Part 2. Langfuse 프로덕션 관측성** | **Ch.04** | `chapters/ch04_langfuse_gateway/` | `gateway_client.py`, `docker-compose.app.yml`, `test_ch04.py` | [`ch04_langfuse_gateway.html`](docs/viz/ch04_langfuse_gateway.html) |
| | **Ch.05** | `chapters/ch05_trace_hybrid/` | `hybrid_tracing.py`, `waterfall_analyzer.py`, `test_ch05.py` | [`ch05_trace_hybrid.html`](docs/viz/ch05_trace_hybrid.html) |
| | **Ch.06** | `chapters/ch06_prompt_governance/` | `seed_prompts.py`, `prompt_loader.py`, `test_ch06.py` | [`ch06_prompt_governance.html`](docs/viz/ch06_prompt_governance.html) |
| **Part 3. 실전 LLM·에이전트 정밀 검증** | **Ch.07** | `chapters/ch07_deterministic_eval/` | `math_verifier.py`, `gateway_score_reporter.py`, `test_ch07.py` | [`ch07_deterministic_eval.html`](docs/viz/ch07_deterministic_eval.html) |
| | **Ch.08** | `chapters/ch08_ragas_eval/` | `rag_pipeline.py`, `run_ragas_eval.py`, `test_ch08.py` | [`ch08_ragas_eval.html`](docs/viz/ch08_ragas_eval.html) |
| | **Ch.09** | `chapters/ch09_judge_reasoning/` | `labor_judge.py`, `calibrate_judge.py`, `reasoning_debugger.py`, `test_ch09.py` | [`ch09_judge_reasoning.html`](docs/viz/ch09_judge_reasoning.html) |
| | **Ch.10** | `chapters/ch10_guardrails_redteam/` | `input_guardrail.py`, `output_guardrail.py`, `run_redteam.py`, `test_ch10.py` | [`ch10_guardrails_redteam.html`](docs/viz/ch10_guardrails_redteam.html) |
| **Part 4. 검증 기반 최적화와 신뢰성 자동화** | **Ch.11** | `chapters/ch11_optimization/` | `parallel_graph.py`, `effort_router.py`, `prompt_compressor.py`, `benchmark.py`, `test_ch11.py` | [`ch11_optimization.html`](docs/viz/ch11_optimization.html) |
| | **Ch.12** | `chapters/ch12_reliability_cicd/` | `resilient_model.py`, `upload_golden_dataset.py`, `quality_gate.py`, `test_ch12.py` | [`ch12_reliability_cicd.html`](docs/viz/ch12_reliability_cicd.html) |

---

## 4. 빠른 시작 (Quick Start) & CI/CD 품질 게이트 (DoD)

```bash
# 1. 환경 설정 및 의존성 동기화
cp .env.example .env
uv sync --extra dev

# 2. Docker 인프라 기동 (외부 PostgreSQL[langfuse_db/hr_app_db 분리] + Langfuse + AI Gateway)
docker compose -f infra/docker-compose.yml --profile local up -d --build

# 3. 12개 챕터 전체 단위 테스트 및 CI/CD 품질 게이트 실행
uv run pytest -v
uv run python chapters/ch12_reliability_cicd/quality_gate.py
```

| 검증 항목 | 평가 방식 | 통과 임계치 | 실패 시 조치 |
| :--- | :--- | :---: | :--- |
| **급여·수당 수치 정확도** | `ch07` 결정론적 산식 1원 단위 대조 | **100.0%** | 즉시 배포 차단 (`exit 1`) |
| **Pydantic 스키마 준수율** | `ch07` 구조화 출력 검증 | **100.0%** | 즉시 배포 차단 (`exit 1`) |
| **법령 근거 충실도 (Faithfulness)** | `ch08` RAGAS + `ch09` Judge | **95.0% 이상** | 배포 차단 및 실패 Trace 링크 출력 |
| **보안·레드팀 방어율** | `ch10` 가드레일 + 레드팀 30건 | **100.0% (FP 0%)** | 즉시 배포 차단 (`exit 1`) |
| **응답 지연 시간 (p95)** | `ch11` 벤치마크 측정 | **4.0초 이하** | 경고 또는 배포 차단 |

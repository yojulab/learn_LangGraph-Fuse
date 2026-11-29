# LangChain · LangGraph · LangFuse 실무 에이전트 엔지니어링

> **프로토타입을 넘어 실제 프로덕션에서 관측·평가·복구 가능한 AI 에이전트 시스템 구축 과정 및 통합 코드 저장소**

---

## 핵심 서사 (Narrative)

```text
컨텍스트 엔지니어링 (LangChain)
  → 프롬프트·스킬 코드화 및 3단계 AI 폴백 모드
    → 루프 엔지니어링 및 멀티 에이전트 (LangGraph)
      → 관측·평가·운영 (LangFuse)
        → 서비스 배포 (FastAPI + SSE + Docker)
```

- **RAG 최소화 원칙:** 청킹·임베딩·벡터DB 튜닝 등 RAG 심화 주제는 분리하고, 이미 구축된 검색기를 에이전트가 호출하는 경량 블랙박스 스킬(`sommelier_lookup`) 1종으로 바인딩하는 인터페이스 수준으로만 다룹니다.
- **Before → After 전환 중심:** 단순 문자열 결합·`while` 루프·하드코딩 프롬프트(`Before`)를 LangChain LCEL, LangGraph `StateGraph`, 3단계 AI 폴백, LangFuse 정량 평가(`After`)로 리팩토링합니다.

---

## 커리큘럼 구조 (4 Parts · 11 Chapters)

| Part | Chapter | 폴더 | 핵심 주제 |
| :--- | :--- | :--- | :--- |
| **Part 1. 컨텍스트 엔지니어링과 LangChain** | Ch 1 | `chapters/ch01_prompt_skills_coding/` | 개발환경, YAML 프롬프트 코드화, Pydantic 스킬 레지스트리 |
| | Ch 2 | `chapters/ch02_context_to_langchain/` | Select · Compress · Structure LCEL 파이프라인 |
| | Ch 3 | `chapters/ch03_ai_fallback_mode/` | 3단계 AI 폴백 모드 (Primary → Degraded AI → Rule) |
| **Part 2. 루프 엔지니어링과 LangGraph** | Ch 4 | `chapters/ch04_langgraph_basics_tools/` | StateGraph 기초, ToolNode, 실시간 스트리밍 |
| | Ch 5 | `chapters/ch05_loop_to_langgraph/` | `while` 루프 → Maker-Checker 그래프, `Send` API 병렬 ToT |
| | Ch 6 | `chapters/ch06_memory_and_hitl/` | Checkpointer 영속화, HITL `interrupt` 및 Time-Travel |
| **Part 3. 멀티 에이전트 오케스트레이션** | Ch 7 | `chapters/ch07_multiagent_decomposition/` | 도메인 멀티 에이전트 분해 및 스킬 매핑 |
| | Ch 8 | `chapters/ch08_supervisor_resilience/` | Supervisor 동적 위임 및 복원력 있는 라우팅 |
| | Ch 9 | `chapters/ch09_production_package/` | 노트북 → 프로덕션 패키지 리팩토링 (`travel_graph`) |
| **Part 4. LangFuse LLMOps와 배포** | Ch 10 | `chapters/ch10_langfuse_observability/` | LangFuse Self-Hosted, CallbackHandler, 원격 프롬프트 동기화 |
| | Ch 11 | `chapters/ch11_eval_and_deployment/` | LangFuse Dataset 자동 평가, FastAPI + SSE + Streamlit 배포 |

---

## 빠른 시작 (Quick Start)

### 1. 환경 변수 및 의존성 설치

```bash
cp .env.example .env
# .env 파일에 OPENAI_API_KEY 등 필요한 키 입력

# uv 또는 pip를 이용한 설치
uv sync --all-extras
# 또는
pip install -e ".[dev]"
```

### 2. 테스트 실행 (API 키 없이 Mock 기반 실행 가능)

```bash
make test
```

### 3. Docker 스택 실행

```bash
# 로컬 개발용 (App + PostgreSQL Checkpointer)
make dev-up

# LangFuse Self-Hosted 관측성 스택
make langfuse-up

# 프로덕션 통합 스택 (Ch 11)
make prod-up
```

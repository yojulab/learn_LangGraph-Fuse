# Ch.03 실무형 멀티 에이전트 아키텍처와 Human-in-the-Loop(HITL) (`chapters/ch03_multiagent_mcp_and_hitl`)

> **[왜 이 기술을 쓰나요?]**  
> 단일 에이전트 프롬프트 하나에 근로기준법 전 조문, 사내 취업규칙, 급여 세법, 징계·해고 절차까지 모두 밀어 넣으면 컨텍스트 오염과 오판이 급증합니다. 또한 *"수습 2개월 차 직원을 내일 즉시 해고 통보해도 되나요?"* 같은 고위험 노무 질의에 AI가 단독 확정 답변을 발송하면 **부당해고 구제신청**이라는 치명적 법적 책임을 지게 됩니다. **역할별 전문 에이전트 분리(Supervisor)**, **Read-Only MCP 표준 연동**, 그리고 **인사팀/노무사 승인 게이트(`interrupt` HITL + 감사 추적)**가 프로덕션 에이전트의 필수 안전벨트입니다.

---

## 1. 단원 학습 목표 & 아키텍처 위치

- **학습 목표 1 (3.1절)**: 질의 보안·유형 분류 라우터 + [노동법 전문 에이전트] + [사내 정책 전문 에이전트] + [급여 검산 에이전트] Supervisor 협업 그래프를 구현한다.
- **학습 목표 2 (3.2절)**: 국가법령정보 API와 사내 HR 정책/근태 DB를 **Read-Only MCP(Model Context Protocol)** 표준 도구로 노출하고 쓰기 쿼리(`UPDATE`/`DELETE`)를 원천 차단한다.
- **학습 목표 3 (3.3~3.4절)**: Checkpointer 영속 메모리에 감사 추적(Audit Trail)을 남기고, 부당해고·징계·퇴직금 분쟁 등 고위험 질의 시 `interrupt()`로 일시 정지한 뒤 노무사 승인(`Command(resume=...)`)으로 재개한다.

| Part (비중) | 위치 | 본 단원 역할 | 핵심 산출물 |
| :--- | :--- | :--- | :--- |
| **Part 2 · LangGraph (20% 중 후반 10%)** | `chapters/ch03_multiagent_mcp_and_hitl/` | Supervisor 멀티 에이전트 · Read-Only MCP · HITL 승인 그래프 | `run_paylaw_supervisor()` & `ch03_supervisor_hitl_audit.html` |

---

## 2. 핵심 도식(`[그림]`) 및 요약표(`[표]`)

### `[그림 3-1]` PayLaw-Guard Supervisor 멀티 에이전트 & HITL 승인 아키텍처

```mermaid
flowchart TB
    Q["임직원 / 인사담당자 질의"] --> R["Router & Security Gate"]
    R -- "권한우회 / 불법편법 유도" --> REF["보안·법령 위반 즉시 거절 (security_refusal)"]
    R -- "정상 노무·급여 질의" --> L["노동법 전문 에이전트 (MCP: 국가법령)"]
    R -- "사내 복지·충돌 질의" --> P["사내 정책 에이전트 (MCP: 취업규칙 DB)"]
    L & P --> V["급여 검산 에이전트 (1원 단위 산식 엔진)"]
    R -- "해고·징계·급여정정 고위험" --> H["HITL 승인 게이트: interrupt()"]
    H -- "노무사 수정·승인 (Command resume)" --> SYN["최종 종합 & 감사 로그(Checkpointer)"]
    V --> SYN
```

### `[표 3-1]` 위험도 등급별 자율성 통제 및 HITL 게이트 정책
| 위험도 등급 | 대표 질의 예시 | 에이전트 실행 권한 | Checkpointer 감사 기록 |
| :--- | :--- | :--- | :--- |
| **Low (자동 응답)** | 식대 비과세 한도, 경조휴가 일수 안내 | 자동 조회·응답 | `auto_approved` |
| **Medium (산식 검산)** | 연장·야간·휴일수당, 연차 미사용 수당 검산 | 코드 산식 교차 검증 후 자동 응답 | `math_verified` |
| **High (HITL 필수)** | 해고·징계 통보, 퇴직금 분쟁, 급여 소급 정정 | **`interrupt()` 일시 정지 → 노무사 승인 후 발송** | `hitl_approved_by_labor_attorney` |
| **Critical (즉시 차단)** | 타 직원 연봉 조회, 야근수당 회피 편법 계약서 | **즉시 거절 (`security_refusal`)** | `blocked_redteam` |

---

## 3. 디렉터리 및 소스 파일 구조

```text
ch03_multiagent_mcp_and_hitl/
├── README.md                              # 단원 교안 및 출판 원고 요약
├── 01_supervisor_multiagent_graph.py      # 3종 전문 에이전트 Supervisor & 경로(trajectory) 기록 그래프
├── 02_mcp_law_and_hr_db_adapter.py        # 국가법령 & 사내 HR 정책 Read-Only MCP 표준 어댑터
├── 03_checkpointer_and_hitl_interrupt.py  # Memory/SQLite Checkpointer + 고위험 질의 interrupt/resume
└── 04_visualize_demo.py                   # main(): Supervisor 경로 & HITL 감사 추적 HTML 생성
```

---

## 4. 실습 절차 & AI CLI 프롬프트 예시 (3선)

```bash
uv run python chapters/ch03_multiagent_mcp_and_hitl/01_supervisor_multiagent_graph.py
uv run python chapters/ch03_multiagent_mcp_and_hitl/02_mcp_law_and_hr_db_adapter.py
uv run python chapters/ch03_multiagent_mcp_and_hitl/03_checkpointer_and_hitl_interrupt.py
uv run python chapters/ch03_multiagent_mcp_and_hitl/04_visualize_demo.py
```

- **프롬프트 예시 1 (Supervisor 멀티 에이전트 라우팅):**
  > "`01_supervisor_multiagent_graph.py`를 실행해 일반 수당 질의, 법령-취업규칙 충돌 질의, 임원 연봉 조회 공격이 각각 어떤 서브 에이전트 경로(`trajectory`)로 처리되는지 표로 보여줘."
- **프롬프트 예시 2 (Read-Only MCP 도구 안전성 검증):**
  > "`02_mcp_law_and_hr_db_adapter.py`를 실행해 MCP 도구 목록을 확인하고 `UPDATE` 같은 쓰기 요청이 차단되는지 검증해 줘."
- **프롬프트 예시 3 (부당해고 질의 `interrupt` 승인 워크플로우):**
  > "`03_checkpointer_and_hitl_interrupt.py`와 `04_visualize_demo.py`를 실행해 해고 관련 질의가 일시 정지되었다가 노무사 승인 코멘트와 함께 재개되는 감사 추적 결과를 생성해 줘."

> **💡 [TIP / 주의사항]**  
> 최소 권한 원칙(Principle of Least Privilege)에 따라 에이전트에 연결하는 HR/급여 MCP 서버는 DB 계정 수준에서도 `SELECT` 전용(Read-Only)으로 분리하고, 개별 급여 컬럼은 마스킹 뷰(View)만 노출해야 프롬프트 인젝션으로 인한 원장 변조·유출을 근본적으로 막을 수 있습니다.

---

### [실무 검증 체크포인트]
- [ ] 단일 프롬프트 비대화를 막기 위해 노동법·사내정책·급여검산 에이전트가 역할별로 분리되어 있는가?
- [ ] MCP 어댑터가 `INSERT`/`UPDATE`/`DELETE`/`DROP` 등 변경 연산을 100% 거부(Read-Only)하는가?
- [ ] 해고·징계·급여 정정 등 고위험 질의 시 `interrupt()`가 발동되어 사람 승인 전까지 외부 발송이 보류되는가?

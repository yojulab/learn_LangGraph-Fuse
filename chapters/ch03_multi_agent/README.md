# Ch.03 Router-Specialist + `PolicyValidator` + Subgraph (`chapters/ch03_multi_agent`)

> **[왜 이 기술을 쓰나요?]**  
> 하나의 단일 프롬프트에 근로기준법 검색, 사내 취업규칙 RAG, 급여 산식, 그리고 **유리조건 우선 원칙(근로기준법 제15조·제97조)** 검증까지 모두 우겨넣으면 사내 취업규칙의 위법 조항(예: *"연장수당 120% 지급"*)을 그대로 인용하는 치명적 오답이 발생합니다. 도메인 전문가 서브그래프와 독립 검증자(`PolicyValidator`)를 분리해 위법 초안을 자동 교정합니다.

---

## 1. 핵심 구조 도식 (`[그림 3-1]`) 및 역할 정의 (`[표 3-1]`)

```mermaid
flowchart LR
    U["직원 질의"] --> R["router_node (Command)"]
    R --> L["labor_law_subgraph"]
    R --> P["policy_subgraph"]
    R --> C["payroll_subgraph"]
    L --> V["policy_validator_node"]
    P --> V
    C --> V
    V -- "규정 위반 & retry_count < 2" --> P
    V -- "검증 통과 / HR 에스컬레이션" --> M["composer_node"]
```

| 모듈 | 역할 | 책임 상태 필드 |
| :--- | :--- | :--- |
| `router_node` | `Command(goto=...)` 기반 도메인 분기 | `intent` |
| `labor_law_subgraph` / `policy_subgraph` / `payroll_subgraph` | 근로기준법·취업규칙·급여 산식 독립 서브그래프 | `domain_result` |
| `policy_validator_node` (`PolicyValidator`) | 유리조건 우선 원칙 및 미마스킹 PII 검사 (`retry_count < 2` 루프) | `validation_passed`, `retry_count`, `escalated_to_hr` |
| `composer_node` | 최종 `PayrollAuditReport` 조립 및 HR 이관 안내 | `audit_report`, `final_answer` |

---

## 2. 실행 및 테스트 명령어

```bash
uv run python -m chapters.ch03_multi_agent.supervisor_graph
uv run pytest chapters/ch03_multi_agent/test_ch03.py -v
```

### [실무 검증 체크포인트]
- [x] 취업규칙 제14조(연장 1.2배)나 제19조(신입 연차 5일 제한) 입력 시 `PolicyValidator`가 이를 무효화하고 근로기준법(1.5배 / 11일)으로 교정하는가?
- [x] 취업규칙 제15조(야간 0.6배 가산)처럼 법정 기준보다 유리한 조항은 사내취업규칙으로 우선 유지되는가?
- [x] `retry_count >= 2` 초과 시 무한 루프 없이 즉시 HR 담당자 에스컬레이션으로 전환되는가?

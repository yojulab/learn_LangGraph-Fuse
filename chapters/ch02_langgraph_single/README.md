# Ch.02 `StateGraph`, Tool-First, `PostgresSaver`, HITL (`chapters/ch02_langgraph_single`)

> **[왜 이 기술을 쓰나요?]**  
> 에이전트가 스스로 도구를 고르는 ReAct 루프만 믿으면 고위험 급여 정정(100만 원 이상)을 사람 확인 없이 확정하거나, 산식 도구를 건너뛰고 추정치를 답하는 사고가 납니다. **툴 퍼스트(Tool-First)** 상태 그래프로 `"입력 파싱 → 산식 도구 확정 → (100만 원 이상 시 interrupt() 정지) → LLM 해설 → PII 마스킹"` 순서를 코드로 고정합니다.

---

## 1. 핵심 상태 전이 도식 (`[그림 2-1]`)

```mermaid
flowchart LR
    A["parse_input"] --> B["run_payroll_tool"]
    B --> C{"is_high_risk\n>= 1,000,000원?"}
    C -- "No" --> D["generate_explanation"]
    C -- "Yes" --> H["interrupt()\nHR 담당자 승인 대기"]
    H -- "Command(resume=...)" --> D
    D --> E["postprocess_mask"] --> F(["PayrollAuditReport"])
```

| 노드 / 구성 요소 | 책임 | 비고 |
| :--- | :--- | :--- |
| `SingleAgentState(MessagesState)` | `intent`, `calc_result`, `is_high_risk`, `audit_report` 명시적 관리 | 멀티턴 `thread_id` 문맥 유지 |
| `PostgresSaver` (`InMemorySaver` 폴백) | `hr_app_db` 체크포인트 영속화 | 컨테이너 재시작 후에도 승인 대기 재개 가능 |
| `interrupt()` & `Command(resume=...)` | 100만 원 이상 고액 정정 시 즉시 정지 및 HR 승인/반려 재개 | 과도한 자율성 차단 |

---

## 2. 실행 및 테스트 명령어

```bash
uv run python -m chapters.ch02_langgraph_single.graph_tool_first
uv run pytest chapters/ch02_langgraph_single/test_ch02.py -v
```

### [실무 검증 체크포인트]
- [x] 동일 `thread_id`에서 이전 턴 통상시급 상태가 후속 질문에 이어지는가?
- [x] 산정액 100만 원 이상 시 `interrupt()`로 정확히 정지하고 `Command(resume=...)`로 승인·반려가 반영되는가?
- [x] 후처리 단계(`postprocess_mask`)에서 사용자 메시지의 PII가 마스킹되는가?

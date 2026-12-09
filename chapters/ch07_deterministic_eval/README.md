# Ch.07 로직·산식 1원 단위 검산 + 응답 헤더 Score API (`chapters/ch07_deterministic_eval`)

> **[왜 이 기술을 쓰나요?]**  
> LLM-as-a-Judge는 호출당 1~3초와 API 비용이 들며 숫자 채점에 약합니다. 구조화 출력(`PayrollAuditReport`)으로 받은 금액·조문 정규식(`제\d+조`)·면책 문구는 **1ms 미만(< 1ms)의 결정론적 코드 검증기**로 1차 필터링하고, AI Gateway 응답 헤더의 `langfuse-trace-id`로 즉시 `score=0/1`을 역전송해야 합니다.

---

## 1. 검증 흐름 (`[그림 7-1]`)

```mermaid
flowchart LR
    Resp["AI Gateway 응답\n+ langfuse-trace-id 헤더"] --> Verifier["math_verifier.py\n(< 1ms · 1원 단위 검산)"]
    Engine["shared/payroll_engine.py"] --> Verifier
    Verifier -- "math_accuracy=0/1\nschema_valid=0/1 + comment" --> ScoreAPI["Langfuse Score API\n(/api/public/scores)"]
```

---

## 2. 실행 및 테스트 명령어

```bash
uv run python -m chapters.ch07_deterministic_eval.gateway_score_reporter
uv run pytest chapters/ch07_deterministic_eval/test_ch07.py -v
```

### [실무 검증 체크포인트]
- [x] 단 1원의 오차(`300,000원` vs `299,999원`)라도 `math_accuracy=0`으로 즉시 포착되는가?
- [x] 단일 리포트 검증 시간이 1ms 미만(`< 1ms`)인가?
- [x] Gateway 응답 헤더의 `langfuse-trace-id`·`langfuse-observation-id`에 점수(`0`)와 오류 사유(`comment`)가 정확히 매핑되는가?

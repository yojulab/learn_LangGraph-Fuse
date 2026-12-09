# Ch.01 모델 추상화, `RunnableLambda`, Structured Output (`chapters/ch01_langchain_core`)

> **[왜 이 기술을 쓰나요?]**  
> 급여·노무 에이전트에서 *"시급 20,000원 × 1.5 × 18시간"* 계산을 LLM의 확률적 토큰 생성에 맡기면 자리올림 환각으로 임금체불(근로기준법 제43조·제56조 위반) 사고가 발생합니다. **"계산은 파이썬(`RunnableLambda`)이 1원 단위로, 해석은 LLM(`with_structured_output(method="json_schema")`)이"** 수행하도록 역할을 분리하고, `init_chat_model` 팩토리로 상용 LLM과 사내 온프레미스 `vLLM`을 코드 수정 없이 전환하는 기반을 세웁니다.

---

## 1. 핵심 아키텍처 도식 (`[그림 1-1]`) 및 구성표 (`[표 1-1]`)

```mermaid
flowchart LR
    A["직원 입력 + PII 마스킹"] --> B["RunnableLambda\ncalc_overtime_pay()"]
    B --> C["init_chat_model()\nOpenAI / Anthropic / vLLM"]
    C --> D["with_structured_output\nPayrollAuditReport (json_schema)"]
```

| 모듈 / API | 역할 | 실무 검증 포인트 |
| :--- | :--- | :--- |
| `init_chat_model` | OpenAI / Anthropic / 사내 `vLLM` 단일 인터페이스 추상화 | 민감 급여 원장 처리 시 온프레미스 모델로 즉시 전환 |
| `RunnableLambda(calc_overtime_pay)` | 연장(1.5x)·야간(0.5x 가산)·휴일(1.5x/2.0x) 1원 단위 결정론적 계산 | 산술 환각 0% 보장 |
| `with_structured_output(..., method="json_schema")` | `PayrollAuditReport` 스키마 100% 강제 | `ch07` 결정론적 검증기(< 1ms)의 직접 입력 계약 |
| `RunnableWithMessageHistory` + `trim_messages(max_tokens=1500)` | 멀티턴 상담 이력 유지 및 컨텍스트 폭주 방지 | 장기 상담 시 토큰 비용 상한 통제 |

---

## 2. 실행 및 테스트 명령어

```bash
uv run python -m chapters.ch01_langchain_core.chain_payroll
uv run pytest chapters/ch01_langchain_core/test_ch01.py -v
```

> **💡 [TIP]** `langchain-openai>=0.3` 환경에서 `method="json_schema"`를 지정하면 모델 디코딩 단계에서 Pydantic 스키마 제약을 강제하므로 필수 필드 누락을 원천 차단할 수 있습니다.

### [실무 검증 체크포인트]
- [x] 10건의 다양한 연장·야간·휴일 입력에 대해 `PayrollAuditReport.calculated_amount`가 산식 엔진과 1원 단위까지 100% 일치하는가?
- [x] 입력에 포함된 주민등록번호·전화번호가 LLM 호출 전 마스킹되는가?
- [x] 멀티턴 이력이 1,500 토큰을 초과할 때 `trim_messages`가 안전하게 슬라이딩 윈도우를 유지하는가?

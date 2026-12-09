# Ch.09 LLM-as-a-Judge + Observation Eval + Reasoning 디버깅 (`chapters/ch09_judge_reasoning`)

> **[왜 이 기술을 쓰나요?]**  
> *"유리조건 우선 원칙을 제대로 적용했는가?"* 같은 법률 해석 품질은 정규식만으로 채점할 수 없어 LLM-as-a-Judge가 필요하지만, 보정되지 않은 Judge는 사람 전문가와 엇갈립니다. **노무사 라벨링 20건 기반 Cohen's Kappa 보정**으로 심판관을 검증하고, 실패 케이스는 **`content_blocks` 추론 요약 + 7단계 실행 로그**로 정확한 결함 지점을 찾아냅니다.

---

## 1. 7단계 실행 흐름 및 실패 진단 (`[그림 9-1]`)

```mermaid
flowchart LR
    A["1.질문수신"] --> B["2.의도분류"] --> C["3.도구선택"] --> D["4.인자생성"] --> E["5.도구실행"] --> F["6.결과해석"] --> G["7.응답생성"]
    C -. "TOOL_MISSELECTION" .-> X["자동 택소노미 태깅"]
    D -. "ARGUMENT_EXTRACTION_ERROR" .-> X
```

---

## 2. 실행 및 테스트 명령어

```bash
uv run python -m chapters.ch09_judge_reasoning.calibrate_judge
uv run python -m chapters.ch09_judge_reasoning.reasoning_debugger
uv run pytest chapters/ch09_judge_reasoning/test_ch09.py -v
```

### [실무 검증 체크포인트]
- [x] `LaborJudgeVerdict`가 `[유리조건 우선(0/1), 조문 정확성(1~5), 개정 시점 유효성(0/1), 채점 근거]` 구조화 스키마를 반환하는가?
- [x] 전문가 샘플 20건 대비 Judge 일치율이 **85% 이상**이며 Cohen's Kappa가 산출되는가?
- [x] 의도적 도구 오호출(`calc_overtime_pay` vs `calc_annual_leave`) 케이스의 실패 단계가 `3단계: 도구선택`으로 자동 식별되는가?

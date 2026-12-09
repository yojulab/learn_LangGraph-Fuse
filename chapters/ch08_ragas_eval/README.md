# Ch.08 RAG Triad (`Precision` / `Recall` / `Faithfulness`) + Langfuse (`chapters/ch08_ragas_eval`)

> **[왜 이 기술을 쓰나요?]**  
> 노동법·취업규칙 RAG에서 오답이 발생했을 때 원인이 **검색기(조문 단서가 잘려 나감)** 인지 **생성기(컨텍스트에 없는 내용을 환각함)** 인지 분리하지 못하면 엉뚱한 프롬프트만 고치게 됩니다. **RAG Triad**(`ContextPrecision`, `ContextRecall`, `Faithfulness`, `AnswerRelevance`)를 비동기(`ascore`) 배치 측정하고 Langfuse Trace Score로 적재해 청크 크기(`300` vs `800`)를 데이터로 의사결정합니다.

---

## 1. RAG Triad 평가 관계 (`[그림 8-1]`)

```mermaid
flowchart LR
    Q(["직원 질문"]) --> C(["검색된 컨텍스트"])
    C --> A(["에이전트 응답"])
    Q -. "ContextPrecision / ContextRecall" .-> C
    C -. "Faithfulness (환각 검증 >= 95%)" .-> A
    Q <-. "AnswerRelevance" .-> A
```

---

## 2. 실행 및 테스트 명령어

```bash
uv run python -m chapters.ch08_ragas_eval.run_ragas_eval
uv run pytest chapters/ch08_ragas_eval/test_ch08.py -v
```

### [실무 검증 체크포인트]
- [x] `ContextPrecision`, `ContextRecall`, `Faithfulness`, `AnswerRelevance` 4개 지표가 `asyncio.gather`로 비동기(`ascore`) 채점되는가?
- [x] `evaluate_and_log()`가 각 샘플의 점수를 해당 `trace_id`의 Langfuse Score로 기록하는가?
- [x] `chunk_size=300`(조문 단서 절단) 대비 `chunk_size=800`(조문 완결 보존)의 `ContextRecall`·`Faithfulness` 우위가 수치로 확인되는가?

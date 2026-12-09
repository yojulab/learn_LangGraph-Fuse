# Ch.05 `CallbackHandler`, OTLP v4, W3C `traceparent` 분산 병합 (`chapters/ch05_trace_hybrid`)

> **[왜 이 기술을 쓰나요?]**  
> Zero-Code AI Gateway(4장)만 쓰면 LLM 호출은 보이지만 앱 내부의 사내 취업규칙 RAG 검색과 Python 급여 산식 도구가 얼마나 걸렸는지는 보이지 않습니다. 반대로 앱에서 `langfuse.openai`까지 함께 켜면 LLM Generation이 2번 중복 기록되어 토큰 비용이 2배로 왜곡됩니다. **OTLP(`x-langfuse-ingestion-version=4`) + W3C `traceparent`** 조합으로 중복 없이 단일 Trace 트리를 완성합니다.

---

## 1. 하이브리드 단일 Trace 트리 (`[그림 5-1]`)

```mermaid
flowchart TD
    T["Trace (동일 32-hex trace_id)"] --> G["Graph Span: paylaw_graph_execution\n(OTLP x-langfuse-ingestion-version=4)"]
    G --> R["RAG Span: policy_and_law_rag_span"]
    G --> P["Tool Span: payroll_engine_tool_span"]
    G -- "W3C traceparent 헤더 전파" --> L["Gateway Generation: ai-gateway-generation\n(LLM TTFT + Token Usage 단일 기록)"]
```

---

## 2. 실행 및 테스트 명령어

```bash
uv run python -m chapters.ch05_trace_hybrid.waterfall_analyzer
uv run pytest chapters/ch05_trace_hybrid/test_ch05.py -v
```

### [실무 검증 체크포인트]
- [x] OTLP HTTP Exporter에 `x-langfuse-ingestion-version=4` 헤더가 설정되어 있는가?
- [x] 앱 내부 `langfuse.openai` 중복 래퍼 없이 LLM Generation이 정확히 1건만 기록되는가?
- [x] `traceparent` 전파로 Graph Span 아래에 Tool/RAG Span과 Gateway Generation이 동일 `trace_id`로 묶이는가?

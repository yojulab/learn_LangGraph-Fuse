# Ch.05 에이전트 루프 정밀 추적: OTLP, 콜백 및 `traceparent` 분산 병합 (`chapters/ch05_otlp_callbacks_and_traceparent`)

> **[왜 이 기술을 쓰나요?]**  
> 4장의 AI Gateway만 쓰면 LLM 호출 입출력은 보이지만, *"급여 에이전트 응답이 왜 15.8초나 걸렸는지 — 사내 규정 DB 검색이 느린 건지, LangGraph 루프가 같은 법령 도구를 4번 중복 호출한 건지"* 내부가 블랙박스로 남습니다. **AI Gateway를 중앙 관문으로 유지하면서도 에이전트 내부 도구·RAG 스팬을 W3C `traceparent` 표준 헤더로 단일 Trace에 병합**하면 거버넌스와 현미경 디버깅을 모두 얻을 수 있습니다.

---

## 1. 단원 학습 목표 & 아키텍처 위치

- **학습 목표 1 (5.1~5.2절)**: AI Gateway 단독 추적과 OTLP/`CallbackHandler`(`x-langfuse-ingestion-version=4`)의 트레이드오프(`[표 5-1]`)를 이해한다.
- **학습 목표 2 (5.3절)**: W3C `traceparent`(`00-<trace_id>-<parent_span_id>-01`) 헤더를 전파해 에이전트 도구/RAG 스팬과 게이트웨이 LLM Generation을 단일 Trace 트리로 병합하고 중복 로깅을 방지한다.
- **학습 목표 3 (5.4절)**: 15초 이상 지연되는 급여 에이전트 트레이스 타임라인에서 병목(과도한 청크 주입·중복 도구 호출·p95 지연)을 자동 진단하고 최적화 전후를 정량 비교한다.

| Part (비중) | 위치 | 본 단원 역할 | 핵심 산출물 |
| :--- | :--- | :--- | :--- |
| **Part 3 · Langfuse v4 (30% 중 2/3)** | `chapters/ch05_otlp_callbacks_and_traceparent/` | W3C `traceparent` 하이브리드 병합 & 15초 병목 해부 | `merge_hybrid_trace()` & `ch05_traceparent_waterfall.html` |

---

## 2. 핵심 도식(`[그림]`) 및 요약표(`[표]`)

### `[그림 5-1]` W3C `traceparent` 기반 AI Gateway + OTLP 하이브리드 단일 Trace 병합

```mermaid
sequenceDiagram
    participant AG as LangGraph Agent (OTLP v4)
    participant TOOL as Tool / RAG Span
    participant GW as Langfuse AI Gateway
    participant LF as Langfuse v4 ClickHouse

    AG->>TOOL: 1. search_company_policy (span_id=a1b2)
    AG->>LF: OTLP Export (trace_id=T1, tool/retriever spans only)
    AG->>GW: 2. POST /chat/completions (traceparent: 00-T1-c3d4-01)
    GW->>LF: Gateway Generation Span (trace_id=T1, parent=c3d4)
    Note over LF: 단일 Trace(T1) 아래 노드 -> 도구 -> LLM 계층 완성!
```

### `[표 5-1]` 게이트웨이 단독 vs OTLP 단독 vs 하이브리드(`traceparent`) 비교
| 평가 항목 | AI Gateway 단독 | OTLP / SDK 단독 | 하이브리드 (`Gateway` + `traceparent`) |
| :--- | :--- | :--- | :--- |
| **에이전트 내부 도구/RAG 스팬** | ❌ 관측 불가 | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| **예산 Cap · 모델 화이트리스트** | ⭐⭐⭐⭐⭐ (중앙 강제) | ❌ 불가 | ⭐⭐⭐⭐⭐ |
| **SPOF(단일 장애점) 완화** | 게이트웨이 의존 | 비동기 백그라운드 전송 | 게이트웨이 장애 시 Direct Fallback 가능 |
| **주의사항** | `FULL` 모드 필수 | 서비스별 키 배포 필요 | **SDK 측 LLM Generation 중복 로깅 OFF 필수** |

---

## 3. 디렉터리 및 소스 파일 구조

```text
ch05_otlp_callbacks_and_traceparent/
├── README.md                              # 단원 교안 및 출판 원고 요약
├── 01_gateway_vs_otlp_callback.py         # Gateway 단독(1개 스팬) vs OTLP 계측(전체 노드·도구 트리) 비교
├── 02_hybrid_traceparent_propagation.py   # W3C traceparent 전파 단일 Trace 병합 & 중복 로깅 방지 검증
├── 03_bottleneck_and_cost_profiler.py     # 15.8초 지연 급여 에이전트 병목 특정 및 2.1초 최적화 비교
└── 04_visualize_demo.py                   # main(): traceparent 병합 구조 & 병목 워터폴 HTML 생성
```

---

## 4. 실습 절차 & AI CLI 프롬프트 예시 (3선)

```bash
uv run python chapters/ch05_otlp_callbacks_and_traceparent/01_gateway_vs_otlp_callback.py
uv run python chapters/ch05_otlp_callbacks_and_traceparent/02_hybrid_traceparent_propagation.py
uv run python chapters/ch05_otlp_callbacks_and_traceparent/03_bottleneck_and_cost_profiler.py
uv run python chapters/ch05_otlp_callbacks_and_traceparent/04_visualize_demo.py
```

- **프롬프트 예시 1 (Gateway vs OTLP 가시성 비교):**
  > "`01_gateway_vs_otlp_callback.py`를 실행해 게이트웨이 단독 모드와 OTLP v4 모드에서 수집되는 Observation 개수와 종류 차이를 비교해 줘."
- **프롬프트 예시 2 (`traceparent` 단일 Trace 병합 검증):**
  > "`02_hybrid_traceparent_propagation.py`를 실행해 모든 스팬의 `trace_id`가 하나로 일치하고 중복 LLM Generation 스팬이 0건인지 확인해 줘."
- **프롬프트 예시 3 (15.8초 급여 트레이스 병목 해부):**
  > "`03_bottleneck_and_cost_profiler.py`와 `04_visualize_demo.py`를 실행해 15.8초 지연의 주원인 노드를 찾고 최적화 후 비용·지연 절감률을 리포트로 생성해 줘."

> **💡 [TIP / 주의사항]**  
> 하이브리드 추적 시 LangChain `CallbackHandler`와 AI Gateway가 동시에 LLM 호출(`GENERATION` 스팬)을 기록하면 **토큰 비용이 2배로 중복 집계**됩니다. 하이브리드 모드에서는 에이전트 측 OTLP Exporter에서 `GENERATION` 스팬을 필터링하고 게이트웨이의 `GENERATION`만 남기세요!

---

### [실무 검증 체크포인트]
- [ ] OTLP 수집 헤더에 `x-langfuse-ingestion-version: 4`가 명시되어 있는가?
- [ ] 에이전트가 생성한 W3C `traceparent`의 32자리 `trace_id`가 AI Gateway LLM 스팬에 그대로 승계되는가?
- [ ] 하이브리드 추적 시 동일 LLM 호출이 두 번 집계(Double Counting)되지 않도록 중복 방지 필터가 동작하는가?

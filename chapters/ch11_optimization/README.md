# Ch.11 Fan-out 병렬화, Reasoning Effort 라우팅, 프롬프트 압축 (`chapters/ch11_optimization`)

> **[왜 이 기술을 쓰나요?]**  
> 가드레일 검사, 근로기준법 조회, 취업규칙 RAG를 직렬로 호출하고 단순 식대 질문까지 최고가 고추론(`high` effort) 모델에 장문 프롬프트로 보내면 응답 지연이 5~10초로 치솟고 월 토큰 비용이 폭증합니다. **낙관적 병렬 실행(Fan-out/Fan-in) + Cascading Effort 라우팅 + 프롬프트 압축**으로 품질 손실 없이 속도와 비용을 동시에 혁신합니다.

---

## 1. 낙관적 병렬 실행 아키텍처 (`[그림 11-1]`)

```mermaid
flowchart LR
    In(["질문"]) --> W1["policy_rag_worker"]
    In --> W2["labor_law_worker"]
    In --> W3["input_guardrail_worker"]
    W1 --> FanIn{"fan_in_synthesizer\nAnnotated[list, operator.add]"}
    W2 --> FanIn
    W3 --> FanIn
    FanIn -- "가드레일 차단" --> Block(["LLM 호출 전 즉시 거절"])
    FanIn -- "통과" --> Route["압축 프롬프트 + Effort Cascading"]
```

---

## 2. 실행 및 테스트 명령어

```bash
uv run python -m chapters.ch11_optimization.benchmark
uv run pytest chapters/ch11_optimization/test_ch11.py -v
```

### [실무 검증 체크포인트]
- [x] 최적화 전(`ch03`) 대비 `p95 Latency`가 **40% 이상 단축**되고 `4.0초 이하`를 만족하는가?
- [x] 프롬프트 압축과 `low`/`high` effort 라우팅으로 평균 토큰 비용이 **30% 이상 절감**되는가?
- [x] 최적화 후에도 검증 점수(`ch07` 산식 + `ch09` Judge) 하락이 **1%p 이내(0.0%p)** 로 유지되는가?

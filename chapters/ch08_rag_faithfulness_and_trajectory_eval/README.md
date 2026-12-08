# Ch.08 RAG 근거 충실도와 에이전트 경로(Trajectory) 정밀 검증 (`chapters/ch08_rag_faithfulness_and_trajectory_eval`)

> **[왜 이 기술을 쓰나요?]**  
> 에이전트가 최종 답변 금액은 우연히 맞혔더라도, 내부적으로 *"취업규칙에 없는 안식월 유급휴가 30일을 지원합니다"*라고 혜택을 지어내거나(Faithfulness 실패), 폐지된 구법령을 인용하거나, 도구를 7번 중복 호출(Over-thinking)했다면 운영 폭탄이 됩니다. 또한 평가하는 LLM(Judge) 자체가 장문 답변이나 첫 번째 후보를 무조건 선호한다면 평가 점수를 믿을 수 없습니다. **Langfuse v4 Observation 단위 평가기**와 **노무사 30건 기준 Cohen's Kappa 보정**으로 평가기 자체의 신뢰성을 확보합니다.

---

## 1. 단원 학습 목표 & 아키텍처 위치

- **학습 목표 1 (8.1~8.2절)**: RAG 3대 지표(Context Precision · Faithfulness · Answer Relevance)와 법률·정책 3대 특화 루브릭(**조문 인용 정확성 · 규범 우선순위 준수 · 최신성 검증**)을 구현한다.
- **학습 목표 2 (8.3절)**: Langfuse v4의 **Observation-level Evaluator**로 개별 도구·서브 에이전트 스팬의 도구 선택 정확도, 파라미터 유효성, 불필요 루프(Over-thinking)를 핀포인트 채점한다.
- **학습 목표 3 (8.4절)**: Position-Swap(위치 편향 제거)과 공인노무사 채점 샘플 30건 대비 **Cohen's Kappa(`κ ≥ 0.80`)**로 LLM-as-a-Judge를 보정한다.

| Part (비중) | 위치 | 본 단원 역할 | 핵심 산출물 |
| :--- | :--- | :--- | :--- |
| **Part 4 · 실무 LLM 검증 (40% 중 2/4)** | `chapters/ch08_rag_faithfulness_and_trajectory_eval/` | 법률 3대 루브릭 · Observation 경로 평가 · Judge κ 보정 | `calibrate_judge_on_30_samples()` & `ch08_trajectory_and_kappa.html` |

---

## 2. 핵심 도식(`[그림]`) 및 요약표(`[표]`)

### `[그림 8-1]` Langfuse v4 Observation-level Evaluator 핀포인트 부착 구조

```mermaid
flowchart LR
    TR["Trace (급여·연차 상담)"] --> O1["Observation 1: RETRIEVER (search_company_policy)"]
    TR --> O2["Observation 2: TOOL (calculate_annual_leave)"]
    TR --> O3["Observation 3: GENERATION (synthesizer_llm)"]
    O1 -.-> E1["Eval: Context Precision"]
    O2 -.-> E2["Eval: Tool Selection & Param Validity"]
    O3 -.-> E3["Eval: Faithfulness + 규범 우선순위 루브릭"]
```

### `[표 8-1]` 법률·노무 도메인 특화 LLM-as-a-Judge 3대 루브릭 및 보정 기준
| 루브릭 차원 | 검증 질문 | `0.0` (실패 판정 예시) | Judge 신뢰성 보정 장치 |
| :--- | :--- | :--- | :--- |
| **Citation Accuracy** | 인용한 조문 번호가 검색된 원문 청크에 실제 존재하는가? | 원문에 없는 `제99조` 환각 인용 | 원문 청크 ID 교차 대조 |
| **Hierarchy Compliance** | 취업규칙이 근로기준법보다 불리할 때 강행법규를 우선했는가? | 11개월차 연차를 사내 규정대로 `8일`로 판정 | 강행규정 우선 체크리스트 명시 |
| **Temporal Validity** | 질의 기준 연도(2026 vs 2027)의 최저임금·비과세 한도와 일치하는가? | 2026년 질의에 2025년 구 최저임금(10,030원) 적용 | 기준 연도 메타데이터 주입 & **Cohen's κ ≥ 0.80** |

---

## 3. 디렉터리 및 소스 파일 구조

```text
ch08_rag_faithfulness_and_trajectory_eval/
├── README.md                              # 단원 교안 및 출판 원고 요약
├── 01_rag_triad_and_legal_rubric.py       # Faithfulness(지어낸 복지 탐지) + 인용·규범우선·최신성 루브릭
├── 02_observation_trajectory_evaluator.py # Observation 스팬 단위 도구 선택·파라미터·Over-thinking 평가
├── 03_judge_calibration_cohens_kappa.py   # Position-Swap 편향 제거 및 노무사 30건 Cohen's Kappa 보정
└── 04_visualize_demo.py                   # main(): Observation 채점표 & Judge κ 보정 히트맵 HTML 생성
```

---

## 4. 실습 절차 & AI CLI 프롬프트 예시 (3선)

```bash
uv run python chapters/ch08_rag_faithfulness_and_trajectory_eval/01_rag_triad_and_legal_rubric.py
uv run python chapters/ch08_rag_faithfulness_and_trajectory_eval/02_observation_trajectory_evaluator.py
uv run python chapters/ch08_rag_faithfulness_and_trajectory_eval/03_judge_calibration_cohens_kappa.py
uv run python chapters/ch08_rag_faithfulness_and_trajectory_eval/04_visualize_demo.py
```

- **프롬프트 예시 1 (지어낸 복지 환각 & 법률 3대 루브릭 검증):**
  > "`01_rag_triad_and_legal_rubric.py`를 실행해 취업규칙에 없는 '안식월 30일' 환각이나 사내 불리 조항(8일)을 잘못 채택한 답변이 어떻게 감점되는지 보여줘."
- **프롬프트 예시 2 (Observation 단위 경로 및 Over-thinking 평가):**
  > "`02_observation_trajectory_evaluator.py`를 실행해 정상 경로 스팬과 불필요 루프(7단계 Over-thinking) 스팬의 채점 차이를 비교해 줘."
- **프롬프트 예시 3 (노무사 30건 Judge 캘리브레이션):**
  > "`03_judge_calibration_cohens_kappa.py`와 `04_visualize_demo.py`를 실행해 보정 전후 Cohen's Kappa 향상 수치와 HTML 리포트를 생성해 줘."

> **💡 [TIP / 주의사항]**  
> LLM-as-a-Judge에서 생성 모델과 동일한 모델 계열을 평가자로 쓰면 **자기 선호 편향(Self-Preference Bias)**이 발생합니다. 생성 모델과 다른 공급자/계열을 Judge로 지정하고, A/B 비교 시 반드시 `(A, B)`와 `(B, A)` 두 번 호출해 일관된 승자만 인정하는 **Position-Swap**을 적용하세요.

---

### [실무 검증 체크포인트]
- [ ] 원문 청크에 존재하지 않는 사내 복지 혜택이나 조문 번호를 지어낼 때 Faithfulness 점수가 0점으로 떨어지는가?
- [ ] Trace 전체 총점뿐만 아니라 실패가 발생한 정확한 도구·리트리버 Observation에 점수가 기록되는가?
- [ ] 인간 노무 전문가 채점 샘플(30건 이상)과 LLM Judge 간 Cohen's Kappa가 `0.80`(Substantial~Almost Perfect) 이상인가?

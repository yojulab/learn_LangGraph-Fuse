# Ch.02 상태(State) 기반 그래프 설계와 노무·급여 ReAct 루프 (`chapters/ch02_stategraph_and_paylaw_react`)

> **[왜 이 기술을 쓰나요?]**  
> *"입사 11개월 차 직원의 연차 유급휴가는 며칠인가요?"*라는 질문에 사내 취업규칙만 단일 RAG로 검색하면 *"취업규칙 제24조에 따라 최대 8일입니다"*라는 **위법 오답**을 내놓습니다. 근로기준법 제60조 제2항(1개월 개근 시 1일, 최대 11일)을 함께 조회하고 **강행법규·유리조건 우선의 원칙(근로기준법 제15조·제97조)**으로 교차 검증하려면 선형 체인(LCEL)이 아닌 조건부 분기·재조회·가드레일 루프를 가진 **LangGraph `StateGraph`**가 필수입니다.

---

## 1. 단원 학습 목표 & 아키텍처 위치

- **학습 목표 1 (2.1~2.2절)**: 질의 유형, 조회된 법령 조문, 사내 취업규칙 조항, 산식 결과, 검증 플래그(`is_verified`)를 담는 도메인 특화 `PayLawState`를 설계한다.
- **학습 목표 2 (2.3절)**: 근로기준법 검색·사내 취업규칙 검색·급여 계산기 도구를 연결하고, 필수 파라미터(근속개월·일 통상임금) 누락 시 되묻는 제어 흐름과 **유리조건 우선 ReAct 루프**를 구현한다.
- **학습 목표 3 (2.4절)**: 응답 반환 직전 법정 최저임금(2026년 10,320원) 미달 여부 및 연차 한도 경계값을 규칙 노드로 교차 검증한다.

| Part (비중) | 위치 | 본 단원 역할 | 핵심 산출물 |
| :--- | :--- | :--- | :--- |
| **Part 2 · LangGraph (20% 중 전반 10%)** | `chapters/ch02_stategraph_and_paylaw_react/` | 법령-취업규칙 충돌 해결 ReAct & 결정론적 가드레일 노드 | `build_favorable_priority_graph()` & `ch02_stategraph_favorable_loop.html` |

---

## 2. 핵심 도식(`[그림]`) 및 요약표(`[표]`)

### `[그림 2-1]` 법령 vs 사내 취업규칙 교차 검증 및 유리조건 우선 StateGraph

```mermaid
flowchart LR
    START(["질의 입력"]) --> CHK{"파라미터 완전성 검사"}
    CHK -- "입사일/시급 누락" --> ASK["되묻기 응답 (Clarification)"]
    CHK -- "충족" --> LAW["근로기준법 조회 (제60조: 11일)"]
    LAW --> POL["사내 취업규칙 조회 (제24조: 8일 상한)"]
    POL --> COMP["유리조건 우선 판정 & 수당 계산"]
    COMP --> GRD{"결정론적 가드레일 (최저임금·경계값)"}
    GRD -- "위반 감지" --> WARN["법령 위반 경고 플래그 부착"] --> END(["검증 완료 응답"])
    GRD -- "통과 (is_verified=True)" --> END
```

### `[표 2-1]` 규범 충돌 시 유리조건 우선의 원칙 적용 매트릭스
| 충돌 항목 | 근로기준법 (강행법규) | (주)넥스트워크 취업규칙 | PayLaw-Guard 최종 채택 기준 | 법적 근거 |
| :--- | :--- | :--- | :--- | :--- |
| **입사 11개월 개근 연차** | **11일** (제60조 제2항) | 최대 8일 제한 (제24조 제2항) | **법정 11일 채택** (사내 8일 제한 무효) | 근로기준법 제15조·제97조 |
| **심야 야간근로 가산율** | 통상시급 **50%** (제56조 제3항) | 통상시급 **60%** (제32조 제2항) | **사내 60% 채택** (근로자에게 유리) | 유리조건 우선의 원칙 |
| **만 3년 근속자 연차** | **16일** (15일 + 가산 1일) | **18일** (법정 16일 + 리프레시 2일) | **사내 18일 채택** (근로자에게 유리) | 유리조건 우선의 원칙 |

---

## 3. 디렉터리 및 소스 파일 구조

```text
ch02_stategraph_and_paylaw_react/
├── README.md                              # 단원 교안 및 출판 원고 요약
├── 01_paylaw_state_and_tools.py           # PayLawState 스키마 및 누락 파라미터(입사일·시급) 되묻기 분기
├── 02_favorable_priority_react_loop.py    # 입사 11개월 vs 3년차 연차 유리조건 우선 판정 StateGraph
├── 03_deterministic_guardrail_nodes.py    # 최저임금(10,320원) 미달 및 주 52시간 경계값 가드레일 노드
└── 04_visualize_demo.py                   # main(): 규범 충돌 해결 비교표 & 상태 그래프 HTML 생성
```

---

## 4. 실습 절차 & AI CLI 프롬프트 예시 (3선)

```bash
uv run python chapters/ch02_stategraph_and_paylaw_react/01_paylaw_state_and_tools.py
uv run python chapters/ch02_stategraph_and_paylaw_react/02_favorable_priority_react_loop.py
uv run python chapters/ch02_stategraph_and_paylaw_react/03_deterministic_guardrail_nodes.py
uv run python chapters/ch02_stategraph_and_paylaw_react/04_visualize_demo.py
```

- **프롬프트 예시 1 (누락 파라미터 되묻기 테스트):**
  > "`01_paylaw_state_and_tools.py`를 실행해 근속개월이나 통상임금이 빠진 질의에서 그래프가 추측 계산을 멈추고 되묻기 노드로 분기하는지 확인해 줘."
- **프롬프트 예시 2 (입사 11개월 연차 충돌 해결):**
  > "`02_favorable_priority_react_loop.py`를 실행해 사내 취업규칙(8일 제한)과 근로기준법 제60조(11일) 충돌 시 어떤 기준과 미사용 수당이 산출되는지 보여줘."
- **프롬프트 예시 3 (최저임금 경계값 가드레일):**
  > "`03_deterministic_guardrail_nodes.py`와 `04_visualize_demo.py`를 실행해 시급 10,319원 vs 10,320원 경계 검증 결과와 HTML 시각화를 생성해 줘."

> **💡 [TIP / 주의사항]**  
> 에이전트가 사내 문서 RAG만 조회하고 그래프를 종료(`END`)하지 못하도록, 노동법 관련 키워드(`연차`, `수당`, `퇴직금`, `해고`)가 감지되면 반드시 `law_lookup_node`와 `policy_lookup_node`를 모두 거친 뒤 `conflict_resolver_node`로 진입하게 엣지를 고정(Deterministic Edge)하는 것이 실무 정확도를 비약적으로 높입니다.

---

### [실무 검증 체크포인트]
- [ ] 필수 입력(근속기간·통상임금 등)이 누락되었을 때 LLM이 임의 수치를 가정하지 않고 되묻기 분기를 타는가?
- [ ] 취업규칙이 근로기준법보다 불리한 조항을 포함할 때 강행법규 우선 원칙으로 무효화하는가?
- [ ] 최저임금 미달(1원 차이 포함)을 LLM이 아닌 결정론적 가드레일 노드가 100% 잡아내는가?

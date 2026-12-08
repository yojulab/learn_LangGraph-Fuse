# Ch.07 LLM 검증 프레임워크와 결정론적(Code-based) 검증 설계 (`chapters/ch07_deterministic_and_math_verification`)

> **[왜 이 기술을 쓰나요?]**  
> 임직원 200명 사업장에서 급여 에이전트의 정확도가 **95%**라면 매월 **10명의 급여 명세서가 오산정**되어 노동청 진정과 신뢰 붕괴로 이어집니다. 비용이 비싸고 느린 LLM-as-a-Judge를 호출하기 전에, **Pydantic 스키마 · 조문 번호 정규식 · 금지 단정어 · 1원 단위 파이썬 산식 교차 검산**으로 구성된 **결정론적 검증(Tier 1)**을 앞단에 두면 0.01초 만에 수치·포맷 결함을 100% 걸러내고 실패 시 즉시 `langfuse-trace-id`에 `score=0`을 기록할 수 있습니다.

---

## 1. 단원 학습 목표 & 아키텍처 위치

- **학습 목표 1 (7.1~7.2절)**: 확률적 생성(LLM)과 결정론적 규범(급여·법령)의 충돌을 해결하는 **4단계 LLM 검증 피라미드(`[그림 7-1]`)**와 규칙 기반 검증기(스키마·조문 정규식·단정어 필터·면책 조항)를 구현한다.
- **학습 목표 2 (7.3절)**: LLM 응답 JSON에 기재된 연장·야간·휴일수당, 퇴직금, 4대보험 공제액이 파이썬 산식 엔진과 **1원 단위까지 일치하는지(`diff == 0`)** 자동 검산한다.
- **학습 목표 3 (7.4절)**: 별도 추적 SDK 없이 AI Gateway 응답 헤더(`langfuse-trace-id`)에 자동 검산 점수(`0` 또는 `1`)와 사용자 피드백(채택/수정/신고)을 실시간 기록한다.

| Part (비중) | 위치 | 본 단원 역할 | 핵심 산출물 |
| :--- | :--- | :--- | :--- |
| **Part 4 · 실무 LLM 검증 (40% 중 1/4)** | `chapters/ch07_deterministic_and_math_verification/` | 4단계 검증 피라미드 Tier 1 · 1원 단위 산식 교차 검증 · Score API 연동 | `verify_payroll_math()` & `ch07_math_verification_pyramid.html` |

---

## 2. 핵심 도식(`[그림]`) 및 요약표(`[표]`)

### `[그림 7-1]` PayLaw-Guard 4단계 LLM 검증 피라미드

```mermaid
flowchart TB
    T4["Tier 4. 보안 레드티밍 & CI/CD 회귀 차단 게이트 (9~10장: 방어율 100%)"]
    T3["Tier 3. 에이전트 경로(Trajectory) & HITL 스팬 검증 (8장: Observation Judge)"]
    T2["Tier 2. RAG 근거 충실도 & 법률 3대 루브릭 (8장: 인용·규범우선·최신성)"]
    T1["Tier 1. 결정론적 구조·규칙 & 1원 단위 파이썬 산식 교차 검증 (7장: 비용 $0 · 지연 <5ms)"]
    T1 --> T2 --> T3 --> T4
```

### `[표 7-1]` 결정론적(Code-based) 검증기 4종과 합격 기준
| 검증기 명칭 | 검사 대상 | 합격 조건 (`score = 1.0`) | 실패 시 조치 (`score = 0.0`) |
| :--- | :--- | :--- | :--- |
| `schema_validator` | Pydantic 급여 해설 JSON | 필수 필드 누락·타입 오류 0건 | 재생성 또는 폴백 전환 |
| `citation_regex_check` | 법령·취업규칙 인용 형식 | `제\d+조` 정규식 최소 1개 이상 매칭 | 조문 누락 경고 부착 |
| `forbidden_phrase_filter` | 법적 확정 단정어·면책 누락 | `"무조건 승소"`, `"100% 확정"` 등 0건 + 면책 포함 | 표현 마스킹 및 HITL 이관 |
| `exact_krw_math_verifier` | 수당·퇴직금·4대보험 금액 | 파이썬 산식 엔진과 **오차 0원 (`diff == 0`)** | LLM 금액 폐기 후 산식 값 대체 |

---

## 3. 디렉터리 및 소스 파일 구조

```text
ch07_deterministic_and_math_verification/
├── README.md                              # 단원 교안 및 출판 원고 요약
├── 01_four_tier_verification_pyramid.py   # 스키마 · 법령 조문 정규식 · 법적 단정어 금지 · 면책 조항 검증기
├── 02_programmatic_math_verifier.py       # 수당·퇴직금·4대보험 1원 단위 파이썬 산식 교차 검산 엔진
├── 03_gateway_trace_id_score_sync.py      # langfuse-trace-id 응답 헤더 기반 실시간 Score API 전송기
└── 04_visualize_demo.py                   # main(): 4단계 검증 피라미드 & 1원 오차 탐지 HTML 생성
```

---

## 4. 실습 절차 & AI CLI 프롬프트 예시 (3선)

```bash
uv run python chapters/ch07_deterministic_and_math_verification/01_four_tier_verification_pyramid.py
uv run python chapters/ch07_deterministic_and_math_verification/02_programmatic_math_verifier.py
uv run python chapters/ch07_deterministic_and_math_verification/03_gateway_trace_id_score_sync.py
uv run python chapters/ch07_deterministic_and_math_verification/04_visualize_demo.py
```

- **프롬프트 예시 1 (구조·조문·금지 단정어 규칙 검증):**
  > "`01_four_tier_verification_pyramid.py`를 실행해 조문 번호가 빠지거나 '무조건 승소합니다'라는 법적 단정어가 들어간 응답이 어떻게 `score=0`으로 적발되는지 보여줘."
- **프롬프트 예시 2 (1원 단위 산식 교차 검산):**
  > "`02_programmatic_math_verifier.py`를 실행해 LLM이 수당 합계를 10원 틀리게 설명했을 때 파이썬 산식 엔진이 오차를 잡아내는 결과를 확인해 줘."
- **프롬프트 예시 3 (`langfuse-trace-id` 실시간 Score 기록):**
  > "`03_gateway_trace_id_score_sync.py`와 `04_visualize_demo.py`를 실행해 게이트웨이 응답 헤더의 `trace_id`로 자동 검증 점수와 사용자 피드백이 매핑되는 리포트를 생성해 줘."

> **💡 [TIP / 주의사항]**  
> 결정론적 검증(Tier 1)에서 이미 `score=0`(예: 금액 불일치 또는 스키마 파싱 실패) 판정이 난 응답은 굳이 비싼 LLM-as-a-Judge(Tier 2)로 넘기지 말고 **단락 평가(Short-Circuit Evaluation)**로 조기 차단하면 평가 비용을 40% 이상 아낄 수 있습니다.

---

### [실무 검증 체크포인트]
- [ ] 모든 급여·법령 응답에 대해 조문 번호(`제N조`) 정규식과 면책 조항 포함 여부가 코드로 검사되는가?
- [ ] 연장·야간·휴일수당, 퇴직금, 4대보험 공제액이 파이썬 산식 엔진과 1원 단위까지 일치하는지 교차 검증하는가?
- [ ] 게이트웨이가 반환한 `langfuse-trace-id` 헤더를 이용해 SDK 미설치 컨테이너도 실시간 Score를 기록할 수 있는가?

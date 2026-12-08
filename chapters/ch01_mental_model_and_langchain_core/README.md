# Ch.01 AI 에이전트 멘탈 모델과 LangChain 핵심 컴포넌트 (`chapters/ch01_mental_model_and_langchain_core`)

> **[왜 이 기술을 쓰나요?]**  
> 일반 쇼핑몰 FAQ 챗봇은 배송 안내를 조금 애매하게 답해도 사과로 끝나지만, HR·노무·급여 에이전트에서 *"연장 18시간·야간 4시간 수당"*을 LLM 암산에 맡겨 단 10,000원이라도 과소 산정하면 즉시 **임금체불(근로기준법 제43조·제56조 위반)** 분쟁으로 이어집니다. 또한 사내 보안 정책상 임직원 급여 원장은 외부 API에서 온프레미스 `vLLM`으로 즉시 교체할 수 있어야 합니다. **모델 추상화**와 **"계산은 코드(`RunnableLambda`)가, 해석은 LLM이"** 분리가 모든 검증형 에이전트의 출발점입니다.

---

## 1. 단원 학습 목표 & 4 Parts (1:2:3:4) 아키텍처 위치

- **학습 목표 1 (1.1~1.2절)**: 에이전트 3대 요소(두뇌=법령 해석 LLM, 신경계=규정 우선순위 라우터, 손=급여 계산기·법령 API·사내 규정 DB)와 LangChain 5대 요소 + RAG/MCP 확장 구도를 이해한다.
- **학습 목표 2 (1.3~1.4절)**: 챗 모델 4대 메서드(`invoke`, `stream`, `bind_tools`, `with_structured_output`), 민감 급여용 `vLLM` vs 상용 LLM 하이브리드 추상화, 4대 메시지(`System`/`Human`/`AI`/`Tool`) 격리를 구현한다.
- **학습 목표 3 (1.5절)**: `RunnableLambda`(`calculate_overtime_pay` + PII 마스킹)와 파이프(`|`) 체인, `batch` 실행으로 전 직원 연장·야간·휴일 수당 검증 JSON 리포트를 생성한다.

| Part (비중) | 위치 | 본 단원 역할 | 핵심 산출물 |
| :--- | :--- | :--- | :--- |
| **Part 1 · LangChain (10% · 4H · 40p)** | `chapters/ch01_mental_model_and_langchain_core/` | 공급자 추상화 · 메시지 격리 · 산술 연산 코드 분리 | `PayrollVerificationReport` JSON & `ch01_langchain_paylaw_foundation.html` |

---

## 2. 핵심 도식(`[그림]`) 및 요약표(`[표]`)

### `[그림 1-1]` & `[그림 1-2]` 검증형 급여·노무 에이전트 3대 요소와 생각-행동-관찰 사이클

```mermaid
flowchart LR
    U["직원 질의: 연장 18h · 야간 4h 수당 검산해 줘"] --> ORCH["신경계 (오케스트레이션: 규정 우선순위 라우터)"]
    ORCH <--> BRAIN["두뇌 (모델: 법령·취업규칙 해석 LLM)"]
    ORCH <--> HANDS["손 (도구: 급여 산식 엔진 · 근로기준법 JSON · 사내 취업규칙 DB)"]
    ORCH --> OUT["검증된 급여 리포트 JSON (근거 조문 + 1원 단위 수당)"]
```

### `[표 1-1]` LangChain 5대 핵심 요소 + RAG/MCP 확장 매핑
| 구성 요소 | 역할 | PayLaw-Guard 도메인 적용 |
| :--- | :--- | :--- |
| **Chat Model** | 추론 및 구조화 응답 생성 | 민감 급여=`vLLM`, 복합 법령 해석=상용 LLM (`BaseAIProvider`) |
| **Messages** | 역할별 컨텍스트 격리 (`[그림 1-3]`) | `SystemMessage`(유리조건 우선 지침) vs `ToolMessage`(제56조 원문) 분리 |
| **Prompt Template** | 변수 주입형 정책 템플릿 | 직급·근속개월·적용연도(2026/2027 최저임금) 동적 바인딩 (6장에서 Langfuse 승격) |
| **Tools / RunnableLambda** | 결정론적 외부 실행 (`[그림 1-4]`) | `calculate_overtime_pay`, `mask_pii` — 산술 오차 원천 차단 |
| **Memory + RAG/MCP** | 상태 유지 및 외부 규범 연결 | 사내 취업규칙 RAG(2장) + 국가법령정보 MCP & Postgres Checkpointer(3장) |

### `[표 1-2]` 챗 모델 4대 핵심 메서드와 검증 연계
| 메서드 | 핵심 용도 | 7~10장 검증 파이프라인 직결 포인트 |
| :--- | :--- | :--- |
| `invoke()` / `batch()` | 단건 응답 및 다건 병렬 처리 | 전 직원 급여 질의·50건 골든셋 배치 회귀 평가 |
| `stream()` | 토큰/청크 실시간 스트리밍 | TTFT(첫 토큰 지연 시간) 측정 및 체감 지연 개선 |
| `bind_tools()` | 법령 검색·수당 계산기 스키마 연결 | 8장 Observation 단위 도구 선택 정확도 평가 |
| `with_structured_output()` | Pydantic JSON 스키마 강제 | 7장 수치·조문 번호·면책 조항 결정론적 코드 검증의 핵심 기반 |

---

## 3. 디렉터리 및 소스 파일 구조

```text
ch01_mental_model_and_langchain_core/
├── README.md                              # 단원 교안 및 출판 원고 요약
├── 01_agent_mental_model_and_models.py    # 3대 요소 · vLLM vs 상용 LLM 추상화 · 구조화 출력
├── 02_messages_and_policy_prompts.py      # 4대 메시지 격리(인젝션 방어) 및 직급/연도별 프롬프트 템플릿
├── 03_runnable_overtime_calculator.py     # RunnableLambda(할증 수당 1.5x/2.0x + PII 마스킹) | batch 검산
└── 04_visualize_demo.py                   # main(): 1장 아키텍처 & 임직원 수당 검산 HTML 리포트 생성
```

---

## 4. 실습 절차 & AI CLI 프롬프트 예시 (3선)

```bash
uv run python chapters/ch01_mental_model_and_langchain_core/01_agent_mental_model_and_models.py
uv run python chapters/ch01_mental_model_and_langchain_core/02_messages_and_policy_prompts.py
uv run python chapters/ch01_mental_model_and_langchain_core/03_runnable_overtime_calculator.py
uv run python chapters/ch01_mental_model_and_langchain_core/04_visualize_demo.py
```

- **프롬프트 예시 1 (공급자 추상화 점검):**
  > "`01_agent_mental_model_and_models.py`를 실행해 민감 급여용 vLLM 설정과 법령 추론용 모델이 동일 인터페이스로 구조화 JSON을 반환하는지 확인해 줘."
- **프롬프트 예시 2 (메시지 격리와 프롬프트 템플릿):**
  > "`02_messages_and_policy_prompts.py`에서 `SystemMessage`와 `ToolMessage` 격리가 사용자 프롬프트 인젝션을 어떻게 방어하는지 실행 결과로 설명해 줘."
- **프롬프트 예시 3 (`RunnableLambda` 배치 수당 검산):**
  > "`03_runnable_overtime_calculator.py`와 `04_visualize_demo.py`를 실행해 연장 18시간·야간 4시간 수당 검산 결과와 `ch01_langchain_paylaw_foundation.html`을 생성해 줘."

> **💡 [TIP / 주의사항]**  
> LLM에게 *"20,000원 × 1.5 × 18시간 + 20,000원 × 0.6 × 4시간을 계산해"*라고 시키면 자리올림 환각이 발생할 수 있습니다. 금액 계산은 반드시 `RunnableLambda` 또는 `@tool` 파이썬 함수가 수행하고, LLM은 계산된 숫자와 법령 조문(`ToolMessage`)을 읽어 해설만 작성하도록 역할을 분리하세요.

---

### [실무 검증 체크포인트]
- [ ] `.env.local` 변경만으로 온프레미스 `vLLM`과 상용 LLM을 코드 수정 없이 교체할 수 있는가?
- [ ] 급여·수당 산술 계산이 LLM 프롬프트가 아닌 결정론적 파이썬 함수(`RunnableLambda`)로 분리되어 있는가?
- [ ] `SystemMessage`(강행법규 지침)와 `HumanMessage`(사용자 입력)가 분리되어 있고 입력 전 PII 마스킹이 동작하는가?
- [ ] 최종 출력이 자유 텍스트가 아닌 `PayrollVerificationReport` Pydantic 스키마로 강제되는가?

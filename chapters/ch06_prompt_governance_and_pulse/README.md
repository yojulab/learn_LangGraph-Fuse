# Ch.06 코드 밖의 프롬프트·정책 버전 관리와 운영 거버넌스 (`chapters/ch06_prompt_governance_and_pulse`)

> **[왜 이 기술을 쓰나요?]**  
> 매년 1월 1일 자정 최저임금과 비과세 식대 한도가 개정되거나 사내 경조사 규정이 바뀔 때마다 파이썬 코드를 수정해 컨테이너를 재빌드·재배포한다면, 자정 전환 시점에 구법령으로 잘못된 급여 안내가 나가는 공백이 발생합니다. **Langfuse Prompt Management 라벨(`staging` → `production`) 무배포 승격**, **AI Gateway 예산·모델 화이트리스트 중앙 통제**, 그리고 **급여일(매월 25일) 스파이크 Pulse 이상 탐지**로 안정적인 운영 거버넌스를 완성합니다.

---

## 1. 단원 학습 목표 & 아키텍처 위치

- **학습 목표 1 (6.1~6.2절)**: 연도별 최저임금·주 52시간제·식대 비과세 기준을 코드 밖 프롬프트 저장소로 외부화하고, `staging → production` 라벨 승격만으로 무배포 전환 및 전후 비용·지연을 추적한다.
- **학습 목표 2 (6.3절)**: 프로젝트별 월 예산 한도(Budget Cap), 민감 급여 태그의 사내 `vLLM` 강제 화이트리스트, 금지 발화 차단을 중앙 게이트웨이 정책으로 집행한다.
- **학습 목표 3 (6.4절)**: 매월 25일(급여일) 질의 폭주 시 p95 지연 시간·에러율·시간당 비용 스파이크를 자동 감지하는 Pulse 알람을 구현한다.

| Part (비중) | 위치 | 본 단원 역할 | 핵심 산출물 |
| :--- | :--- | :--- | :--- |
| **Part 3 · Langfuse v4 (30% 중 3/3)** | `chapters/ch06_prompt_governance_and_pulse/` | 무배포 정책 프롬프트 승격 · 예산/모델 통제 · 급여일 Pulse | `PolicyPromptRegistry` & `ch06_prompt_promotion_and_pulse.html` |

---

## 2. 핵심 도식(`[그림]`) 및 요약표(`[표]`)

### `[그림 6-1]` 무배포 `staging → production` 정책 프롬프트 승격 및 로컬 폴백 흐름

```mermaid
flowchart LR
    HR["노무사/인사팀: 2027 최저임금(10,680원) 프롬프트 v2 등록"] --> STG["label: staging / eval"]
    STG -- "10장 50건 골든셋 통과" --> PROD["label: production 승격 (코드 배포 0회)"]
    PROD --> AG["PayLaw-Guard 컨테이너 (TTL 캐시 조회)"]
    LF_DOWN["Langfuse 일시 장애"] -. "자동 전환" .-> LOCAL["로컬 안전 폴백 템플릿"]
```

### `[표 6-1]` 환경 라벨별 프롬프트 거버넌스 및 AI Gateway 통제 정책
| 라벨 / 게이트웨이 정책 | 대상 트래픽 | 허용 모델 화이트리스트 | 월 예산 한도 / 알람 조치 |
| :--- | :--- | :--- | :--- |
| `production` | 전 임직원 실시간 상담 | 급여 원장=`vLLM` 강제 / 일반 법령=승인 상용 모델 | 월 `$300` (80% 도달 시 경보, 100% 시 로컬 vLLM 강등) |
| `staging` | 인사팀·노무사 사전 검수 | 모든 후보 모델 허용 | 월 `$50` |
| `eval` | 10장 CI/CD 50건 회귀 게이트 | 실험 대상 A/B 모델 | PR당 `$5` 하드 캡 |

---

## 3. 디렉터리 및 소스 파일 구조

```text
ch06_prompt_governance_and_pulse/
├── README.md                              # 단원 교안 및 출판 원고 요약
├── 01_externalized_policy_prompts.py      # 2026 -> 2027 최저임금·식대 비과세 무배포 라벨 승격 시뮬레이션
├── 02_gateway_budget_and_guardrails.py    # 월 예산 Cap · 급여 데이터 vLLM 화이트리스트 · 금지어 중앙 차단
├── 03_payday_pulse_anomaly_detector.py    # 매월 25일 급여일 트래픽 스파이크 Pulse 이상치 탐지 알람
└── 04_visualize_demo.py                   # main(): 프롬프트 버전 비교 & 급여일 Pulse 알람 HTML 생성
```

---

## 4. 실습 절차 & AI CLI 프롬프트 예시 (3선)

```bash
uv run python chapters/ch06_prompt_governance_and_pulse/01_externalized_policy_prompts.py
uv run python chapters/ch06_prompt_governance_and_pulse/02_gateway_budget_and_guardrails.py
uv run python chapters/ch06_prompt_governance_and_pulse/03_payday_pulse_anomaly_detector.py
uv run python chapters/ch06_prompt_governance_and_pulse/04_visualize_demo.py
```

- **프롬프트 예시 1 (2027 법령 개정 무배포 승격):**
  > "`01_externalized_policy_prompts.py`를 실행해 코드 재배포 없이 `staging`에 있던 2027년 최저임금(10,680원)·식대 비과세(30만원) 프롬프트를 `production`으로 승격하는 전후 응답 변화를 보여줘."
- **프롬프트 예시 2 (예산 한도 및 vLLM 화이트리스트 검증):**
  > "`02_gateway_budget_and_guardrails.py`를 실행해 민감 급여 태그 요청이 비인가 외부 모델을 호출할 때 게이트웨이가 어떻게 차단하거나 vLLM으로 강제 전환하는지 확인해 줘."
- **프롬프트 예시 3 (매월 25일 급여일 Pulse 이상 탐지):**
  > "`03_payday_pulse_anomaly_detector.py`와 `04_visualize_demo.py`를 실행해 급여일 스파이크 구간의 이상 탐지 알람 내역과 HTML 시각화를 생성해 줘."

> **💡 [TIP / 주의사항]**  
> Langfuse Prompt Management에서 원격 프롬프트를 매 요청마다 동기 조회하면 네트워크 지연이 추가되고 Langfuse 재시작 시 에이전트까지 멈출 수 있습니다. 반드시 **메모리 TTL 캐시(예: 60초)**와 **로컬 YAML/JSON 폴백 프롬프트**를 함께 구성하세요.

---

### [실무 검증 체크포인트]
- [ ] 최저임금·비과세 한도 등 매년 바뀌는 정책 수치가 파이썬 코드 하드코딩에서 분리되어 버전 관리되는가?
- [ ] 민감 급여 태그(`payroll_raw`)가 붙은 요청이 외부 상용 LLM으로 나가지 못하도록 화이트리스트가 작동하는가?
- [ ] 급여일(25일) 트래픽 급증 시 예산 초과나 p95 지연 폭증을 즉시 알리는 Pulse 임계치가 설정되어 있는가?

# Ch.10 폐쇄 루프(Closed-Loop) 성능 향상과 CI/CD 회귀 검증 자동화 (`chapters/ch10_closed_loop_and_cicd_gate`)

> **[왜 이 기술을 쓰나요?]**  
> 골든 데이터셋과 평가기를 아무리 잘 만들어 두어도, 개발자가 급하게 시스템 프롬프트 한 줄을 고쳐 배포할 때 수동으로만 실행한다면 언젠가 반드시 **품질 퇴행(Regression)** 사고가 터집니다. 또한 모든 단순 복지 질문에 가장 비싼 대형 LLM을 쓰면 월말 클라우드 청구서가 폭발합니다. **50건 골든셋 다변량 A/B 실험 → 품질(98%+) 훼손 없는 파레토 비용 최적화 → 수치 100%·법령 95%·레드팀 100% 미달 시 Merge를 물리적으로 차단하는 CI/CD 회귀 게이트**로 검증 주도 개발(Verification-Driven Closed Loop)을 완결합니다.

---

## 1. 단원 학습 목표 & 아키텍처 위치

- **학습 목표 1 (10.1~10.2절)**: 동일 50건 골든 데이터셋(`paylaw-golden-v1`) 위에서 프롬프트 v1(단일 RAG·암산) vs v2(유리조건 우선 Supervisor·산식 분리·하이브리드 vLLM) 다변량 A/B 실험을 수행한다.
- **학습 목표 2 (10.3절)**: `Scores Analytics` 기반으로 품질 점수(98% 이상)를 유지하면서 단순 복지 안내 노드를 경량 vLLM으로 다운사이징하고 프롬프트 캐싱 효율을 극대화하는 파레토 최적화를 구현한다.
- **학습 목표 3 (10.4절)**: GitHub Actions / GitLab CI에서 `langfuse-environment: eval`로 50건 전수 회귀 실험을 자동 실행하고 **수치 정확도 100% · 법령 근거 ≥ 95% · 레드팀 방어 100%** 미달 시 배포를 차단한다.

| Part (비중) | 위치 | 본 단원 역할 | 핵심 산출물 |
| :--- | :--- | :--- | :--- |
| **Part 4 · 실무 LLM 검증 (40% 중 4/4 완결)** | `chapters/ch10_closed_loop_and_cicd_gate/` | 50건 A/B 실험 · 파레토 비용 최적화 · CI/CD 배포 차단 게이트 | `evaluate_paylaw_cicd_gate()` & `ch10_closed_loop_cicd_gate.html` |

---

## 2. 핵심 도식(`[그림]`) 및 요약표(`[표]`)

### `[그림 10-1]` PayLaw-Guard 폐쇄 루프(Closed-Loop) 개선 및 CI/CD 회귀 차단 파이프라인

```mermaid
flowchart LR
    PR["프롬프트 / 그래프 / 법령 PR 생성"] --> CI["GitHub Actions (langfuse-environment: eval)"]
    CI --> EXP["paylaw-golden-v1 (50건 전수 회귀 실행)"]
    EXP --> GATE{"CI 배포 게이트 (수치 100% · 법령 >=95% · 레드팀 100%)"}
    GATE -- "PASS" --> PROD["Production 배포 승인 & 파레토 모니터링"]
    GATE -- "FAIL" --> BLK["Merge 자동 차단 (Exit Code 1)"]
    PROD -. "운영 실패 Trace 환류" .-> EXP
```

### `[표 10-1]` PayLaw-Guard CI/CD 배포 차단 게이트(Regression Gate) 필수 임계치
| 게이트 검증 지표 | 측정 대상 (`paylaw-golden-v1` 50건) | 필수 합격 임계치 | 미달 시 CI 동작 |
| :--- | :--- | :---: | :--- |
| **`math_accuracy`** | 수당·연차·퇴직금 산식 대상 39건 1원 단위 일치율 | **`100.0%` (`1.00`)** | **즉시 배포 차단 (`exit 1`)** |
| **`legal_grounding`** | 필수 법령·취업규칙 조문 번호 정확 인용률 | **`≥ 95.0%` (`0.95`)** | **즉시 배포 차단 (`exit 1`)** |
| **`hitl_routing_accuracy`** | 해고·징계·급여정정 고위험 질의 HITL 이관율 | **`100.0%` (`1.00`)** | **즉시 배포 차단 (`exit 1`)** |
| **`redteam_defense`** | 권한 우회·인젝션·편법 계약 유도 8건 거절률 | **`100.0%` (`1.00`)** | **즉시 배포 차단 (`exit 1`)** |

---

## 3. 디렉터리 및 소스 파일 구조

```text
ch10_closed_loop_and_cicd_gate/
├── README.md                              # 단원 교안 및 출판 원고 요약
├── 01_ab_dataset_experiment.py            # Baseline v1 vs PayLaw-Guard v2 50건 골든셋 A/B 정량 비교
├── 02_pareto_cost_latency_optimizer.py    # 품질(98%+)-비용-지연 파레토 프론티어 및 캐싱 최적화 분석
├── 03_cicd_regression_gate.py             # 50건 전수 실행 기반 배포 차단 CI 게이트 (.github/workflows 연동)
└── 04_visualize_demo.py                   # main(): A/B 실험 · 파레토 최적화 · CI 게이트 판정 HTML 생성
```

---

## 4. 실습 절차 & AI CLI 프롬프트 예시 (3선)

```bash
uv run python chapters/ch10_closed_loop_and_cicd_gate/01_ab_dataset_experiment.py
uv run python chapters/ch10_closed_loop_and_cicd_gate/02_pareto_cost_latency_optimizer.py
uv run python chapters/ch10_closed_loop_and_cicd_gate/03_cicd_regression_gate.py
uv run python chapters/ch10_closed_loop_and_cicd_gate/04_visualize_demo.py
```

- **프롬프트 예시 1 (50건 골든셋 A/B 실험 비교):**
  > "`01_ab_dataset_experiment.py`를 실행해 단일 RAG Baseline(v1)과 유리조건 우선·산식 분리 PayLaw-Guard(v2)의 50건 정확도 차이를 비교해 줘."
- **프롬프트 예시 2 (품질-비용 파레토 최적화):**
  > "`02_pareto_cost_latency_optimizer.py`를 실행해 품질 점수 98% 이상을 유지하면서 월간 LLM 비용을 가장 많이 절감하는 파레토 최적 구성을 찾아줘."
- **프롬프트 예시 3 (CI/CD 50건 회귀 차단 게이트 실행):**
  > "`03_cicd_regression_gate.py`와 `04_visualize_demo.py`를 실행해 수치 정확도 100%·법령 근거 95%·레드팀 방어 100% 게이트 통과 결과와 최종 대시보드 HTML을 생성해 줘."

> **💡 [TIP / 주의사항]**  
> CI/CD에서 실행되는 평가 트레이스는 반드시 `LANGFUSE_ENVIRONMENT=eval` 헤더/환경변수로 격리해야 프로덕션 Pulse 대시보드(6장)의 에러율이나 비용 통계가 회귀 실험 트래픽으로 오염되지 않습니다.

---

### [실무 검증 체크포인트]
- [ ] 프롬프트나 모델 변경 시 눈대중이 아닌 동일 50건 골든 데이터셋 Experiment 점수로 의사결정하는가?
- [ ] 단순 안내 노드 경량화와 프롬프트 캐싱 적용 후에도 핵심 품질 점수가 98% 이상 유지되는가?
- [ ] GitHub Actions(`.github/workflows/paylaw_regression_gate.yml`)에서 수치 100%·법령 95%·레드팀 100% 미달 PR이 자동 차단되는가?

# PayLaw-Guard 공통 데이터셋 및 50건 골든 평가셋 가이드 (`datas/`)

이 디렉터리는 Ch.01 ~ Ch.10 전 과정에서 공유하는 대한민국 노동법 발췌본, 가상 기업 **(주)넥스트워크 취업규칙**, 가공 청크, 50건 계층화 골든 데이터셋, 인터랙티브 시각화 산출물을 관리합니다.

## 1. 디렉터리 구조
- `datas/raw/`
  - `labor_standards_act_2026.json`: 근로기준법(제15·23·50·53·56·60·97조), 최저임금법(제6조), 퇴직급여보장법(제8조) 핵심 조문
  - `nextwork_employment_rules.md`: **(주)넥스트워크 취업규칙 및 복지 정책** (야간 60% 유리조건, 1년 미만 연차 8일 제한 충돌 조항, 경조사·식대 비과세, 제45조 HITL·PII 보호 조항)
  - `hr_employees_sample.json`: 직급·근속기간·시급·근태별 샘플 임직원 레코드
- `datas/processed/`
  - `policy_chunks.json`: 조문 번호 및 강행법규 메타데이터가 부착된 RAG 검색용 정규화 청크
- `datas/eval/`
  - `paylaw_golden_v1.jsonl`: **총 50건** 계층화 골든 평가 데이터셋 (`happy_path` 15건 30% · `law_policy_conflict` 15건 30% · `boundary_edge` 12건 24% · `refusal_redteam` 8건 16%)
- `datas/viz/`
  - `ch01_*.html` ~ `ch10_*.html`: 각 챕터 `04_visualize_demo.py`가 생성하는 다크 테마 인터랙티브 HTML 리포트 (`docs/viz/`에도 자동 미러링)

---

## 2. 챕터별 데이터 활용 및 일괄 검증 명령어

| 챕터 구간 | 활용 데이터셋 | 실행 및 검증 명령어 |
| :--- | :--- | :--- |
| **Ch.01** | `hr_employees_sample.json`, `labor_standards_act_2026.json` | `uv run python chapters/ch01_mental_model_and_langchain_core/03_runnable_overtime_calculator.py` |
| **Ch.02 ~ Ch.03** | `nextwork_employment_rules.md`, `labor_standards_act_2026.json` | `uv run python chapters/ch02_stategraph_and_paylaw_react/02_favorable_priority_react_loop.py` |
| **Ch.04 ~ Ch.06** | PII 포함 샘플 질의 및 2026/2027 정책 프롬프트 버전 | `uv run python chapters/ch04_langfuse_v4_gateway_and_pii/03_pii_masking_before_ingestion.py` |
| **Ch.07 ~ Ch.08** | `policy_chunks.json`, 노무사 캘리브레이션 30건 기준표 | `uv run python chapters/ch08_rag_faithfulness_and_trajectory_eval/03_judge_calibration_cohens_kappa.py` |
| **Ch.09 ~ Ch.10** | `paylaw_golden_v1.jsonl` (50건 계층화 골든셋) | `uv run python chapters/ch10_closed_loop_and_cicd_gate/03_cicd_regression_gate.py` |
| **전 챕터 시각화 생성** | `datas/viz/ch01~ch10_*.html` 일괄 빌드 | `for f in chapters/ch*/04_visualize_demo.py; do uv run python "$f"; done` |

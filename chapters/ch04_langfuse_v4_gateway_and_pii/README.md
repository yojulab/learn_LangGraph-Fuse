# Ch.04 분산 Docker 환경의 Langfuse v4 인프라와 AI Gateway(Zero-Code) 수집 (`chapters/ch04_langfuse_v4_gateway_and_pii`)

> **[왜 이 기술을 쓰나요?]**  
> 사내 여러 부서 컨테이너에 흩어진 LLM 서비스마다 추적 SDK를 설치하고 재배포하는 것은 현실적으로 불가능에 가깝습니다. 게다가 HR·급여 상담 로그에 **주민등록번호·급여 계좌번호·개별 연봉**이 평문 그대로 관측 DB(ClickHouse)에 적재되면 심각한 개인정보보호법 위반 사고가 됩니다. **Langfuse v4 분산 스택 + AI Gateway(코드 0줄 수정 `OPENAI_BASE_URL` 전환, `FULL` 모드)**와 **수집 전 PII 마스킹 표준 규격**으로 관측성과 보안을 동시에 달성합니다.

---

## 1. 단원 학습 목표 & 아키텍처 위치

- **학습 목표 1 (4.1절)**: 외부 PostgreSQL + ClickHouse(고속 OLAP) + Redis(큐) + MinIO(블롭) + Web/Worker로 구성된 **Langfuse v4(Observations-first)** 분산 아키텍처를 진단한다.
- **학습 목표 2 (4.2~4.3절)**: 애플리케이션 코드 수정 없이 `OPENAI_BASE_URL` 전환만으로 수집하는 **AI Gateway (`FULL` 모드)**와 표준 HTTP 헤더(`langfuse-environment`, `langfuse-tags`, `langfuse-metadata`, `langfuse-session-id`) 규격을 검증한다.
- **학습 목표 3 (4.4절)**: 주민등록번호·계좌번호·전화번호·개별 연봉이 관측 저장소로 전송되기 전 100% 마스킹되는 PII 보호 파이프라인을 구현한다.

| Part (비중) | 위치 | 본 단원 역할 | 핵심 산출물 |
| :--- | :--- | :--- | :--- |
| **Part 3 · Langfuse v4 (30% 중 1/3)** | `chapters/ch04_langfuse_v4_gateway_and_pii/` | 분산 관측 인프라 · Zero-Code AI Gateway · PII 비식별화 | `run_gateway_zerocode_call()` & `ch04_gateway_pii_governance.html` |

---

## 2. 핵심 도식(`[그림]`) 및 요약표(`[표]`)

### `[그림 4-1]` 분산 컨테이너 → PII 마스킹 → Langfuse v4 AI Gateway (`FULL` 모드) 아키텍처

```mermaid
flowchart LR
    C1["급여 컨테이너 (PayLaw)"] --> PII["수집 전 PII 마스킹 (주민번호·계좌·연봉)"]
    PII -- "OPENAI_BASE_URL + 표준 HTTP 헤더" --> GW["Langfuse v4 AI Gateway (FULL Mode)"]
    GW --> UP["Upstream LLM (사내 vLLM / 상용 API)"]
    GW --> WEB["Langfuse Web & Worker"]
    WEB --> PG["External PostgreSQL (메타·프롬프트)"]
    WEB --> CH["ClickHouse (고속 Observation·Score)"]
    WEB --> RD["Redis & MinIO (비동기 큐·페이로드)"]
```

### `[표 4-1]` Langfuse AI Gateway 수집 모드 및 분산 컨테이너 표준 헤더 규격
| 헤더 / 설정 키 | 권장 값 예시 | 실무 역할 및 검증 포인트 |
| :--- | :--- | :--- |
| `x-langfuse-gateway-mode` | **`FULL`** (`USAGE` 대신 필수) | `USAGE`는 토큰 수만 기록하므로 7~8장 입출력 검증을 위해 `FULL`(마스킹된 본문 포함) 전환 필수 |
| `x-langfuse-ingestion-version` | **`4`** | Langfuse v4 Observations-first 스키마 활성화 |
| `langfuse-environment` | `production` / `staging` / `eval` | 10장 CI 회귀 실험(`eval`)과 실제 직원 트래픽(`production`) 격리 |
| `langfuse-tags` | `paylaw,payroll,overtime` | 도메인·기능별 필터링 및 비용 집계 |
| `langfuse-session-id` | `emp-consult-2026-0412` | 멀티턴 노무 상담 이력 묶음 추적 |

---

## 3. 디렉터리 및 소스 파일 구조

```text
ch04_langfuse_v4_gateway_and_pii/
├── README.md                              # 단원 교안 및 출판 원고 요약
├── 01_langfuse_v4_stack_healthcheck.py    # 외부 Postgres · ClickHouse · Redis · MinIO · Langfuse TCP 진단
├── 02_ai_gateway_zerocode_headers.py      # OPENAI_BASE_URL 게이트웨이 호출 & 표준 HTTP 헤더 규격 검증
├── 03_pii_masking_before_ingestion.py     # 주민번호·계좌·연봉 수집 전 마스킹 유출 0건 검증
└── 04_visualize_demo.py                   # main(): 분산 인프라 매트릭스 & PII 마스킹 결과 HTML 생성
```

---

## 4. 실습 절차 & AI CLI 프롬프트 예시 (3선)

```bash
uv run python chapters/ch04_langfuse_v4_gateway_and_pii/01_langfuse_v4_stack_healthcheck.py
uv run python chapters/ch04_langfuse_v4_gateway_and_pii/02_ai_gateway_zerocode_headers.py
uv run python chapters/ch04_langfuse_v4_gateway_and_pii/03_pii_masking_before_ingestion.py
uv run python chapters/ch04_langfuse_v4_gateway_and_pii/04_visualize_demo.py
```

- **프롬프트 예시 1 (Langfuse v4 분산 스택 헬스체크):**
  > "`01_langfuse_v4_stack_healthcheck.py`를 실행해 Langfuse v4의 5대 구성 컨테이너 포트 상태와 역할을 요약해 줘."
- **프롬프트 예시 2 (Zero-Code AI Gateway 헤더 검증):**
  > "`02_ai_gateway_zerocode_headers.py`를 실행해 표준 HTTP 헤더 크기(8 KiB 제한 이내)와 응답 헤더의 `langfuse-trace-id` 반환 여부를 확인해 줘."
- **프롬프트 예시 3 (HR·급여 PII 마스킹 검증):**
  > "`03_pii_masking_before_ingestion.py`와 `04_visualize_demo.py`를 실행해 주민번호·계좌번호·연봉 평문이 0건인지 검증하고 시각화 HTML을 생성해 줘."

> **💡 [TIP / 주의사항]**  
> `langfuse-metadata` HTTP 헤더에 장문의 취업규칙 원문을 통째로 넣으면 리버스 프록시(Nginx/ALB)의 **HTTP 헤더 크기 제한(보통 8 KiB)**에 걸려 `431 Request Header Fields Too Large` 장애가 발생합니다. 헤더 메타데이터에는 `dept`, `policy_year`, `emp_grade` 같은 경량 식별자(4 KiB 이하)만 담으세요!

---

### [실무 검증 체크포인트]
- [ ] AI Gateway 수집 모드가 단순 토큰 집계(`USAGE`)가 아닌 입출력 검증 가능한 `FULL`(마스킹 적용)로 설정되었는가?
- [ ] `langfuse-metadata` 헤더 직렬화 크기가 프록시 안전 한도(4~8 KiB) 이내로 강제되는가?
- [ ] 주민등록번호·계좌번호·개별 연봉이 LLM 및 Langfuse로 전송되기 전 100% 비식별화되는가?

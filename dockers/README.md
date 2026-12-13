# PayLaw-Guard 분산 인프라 가이드 (`dockers/`)

> **핵심 원칙:** 비즈니스 인사·급여 DB(`hr_app_db`)와 관측 메타데이터 DB(`langfuse_db`)를 물리적으로 분리하고, 모든 에이전트 컨테이너는 기본적으로 `OPENAI_BASE_URL=http://localhost:8080/openai/v1`을 통해 중앙 **Langfuse AI Gateway (`FULL` 모드)** 를 경유합니다.

---

## 1. 아키텍처 및 구성 파일

| 파일 | 역할 | 핵심 설정 |
| :--- | :--- | :--- |
| `docker-compose.yml` | 로컬(`local`) 및 Langfuse v4 분산(`v4`) 프로파일 통합 정의 | `postgres`, `langfuse`/`langfuse-web`, `langfuse-worker`, `clickhouse`, `redis`, `minio`, `langfuse-ai-gateway`, `nginx-gateway` |
| `postgres/init.sql` | 단일 외부 PostgreSQL 내 데이터베이스·계정 물리 격리 | `langfuse_db`(`langfuse` 계정) vs `hr_app_db`(`hr_admin` 계정 + 임직원 초기 데이터) |
| `nginx/gateway.conf` | 고추론 모델 및 SSE 스트리밍 전용 리버스 프록시 | `proxy_buffering off;`, `proxy_read_timeout 600s;`, `traceparent`·`langfuse-*` 헤더 투과 |
| `gateway_service.py` | 로컬/사내 Zero-Code AI Gateway 서버 (`:8080/openai/v1`) | `langfuse-metadata`(≤ 8 KiB) 검증, W3C `traceparent` 병합, PII 마스킹, `langfuse-trace-id` 응답 헤더 반환 |

---

## 2. AI Gateway `FULL` 수집 모드 활성화 가이드 (필수)

Langfuse AI Gateway는 초기 조직 보안 기본값으로 메타데이터만 수집(`METADATA_ONLY`)할 수 있습니다. 7~9장 검증 파이프라인(산식 검산, RAGAS Faithfulness, LLM-as-a-Judge)이 동작하려면 입출력 원문이 저장되어야 하므로 아래 절차를 반드시 적용합니다.

1. **사전 PII 마스킹 필수:** 게이트웨이 또는 앱 입력 가드레일(`shared/pii_masker.py`)에서 주민등록번호, 계좌번호, 전화번호, 이메일을 마스킹한 뒤 전송합니다.
2. **조직 설정에서 `FULL` 모드 활성화:**
   - Langfuse UI (`http://localhost:3000`) 접속 → **Organization Settings → AI Gateway → Data Collection Mode**를 **`FULL`** 로 전환합니다.
   - 로컬 `dockers/gateway_service.py`는 PII 마스킹이 적용된 메시지와 응답을 `collection_mode: "FULL"` 메타데이터와 함께 Langfuse Ingestion v4 API로 즉시 적재합니다.
3. **고정 시크릿 유지:** `NEXTAUTH_SECRET`, `SALT`, `ENCRYPTION_KEY`(64자 hex)를 재배포 시 절대 변경하지 않도록 `.env`에 영구 고정합니다.

---

## 3. 기동 및 상태 확인 명령어

```bash
# 1) 로컬 실습 프로파일 기동 (PostgreSQL + Langfuse + AI Gateway)
docker compose -f dockers/docker-compose.yml --profile local up -d --build

# 2) 분산 Langfuse v4 풀스택 기동 (ClickHouse + Redis + MinIO + Web/Worker + Nginx 600s)
docker compose -f dockers/docker-compose.yml --profile v4 up -d --build

# 3) 헬스체크 확인
curl -s http://localhost:3000/api/public/health
curl -s http://localhost:8080/health
```

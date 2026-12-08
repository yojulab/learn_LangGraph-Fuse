# 분산 Docker & Langfuse v4 인프라 가이드 (`dockers/`)

Ch.01 ~ Ch.10 실습을 위한 프로파일 기반 Docker Compose 스택입니다.

## 프로파일 구성
- `--profile core`: 외부 PostgreSQL 16 (`db_paylaw_hr` 체크포인터/인사 감사 DB + `db_langfuse_v4` 자동 초기화)
- `--profile langfuse-v4`: Langfuse Web + Worker + ClickHouse + Redis + MinIO 분산 아키텍처 및 AI Gateway 엔드포인트
- `--profile app`: 전 챕터 실습 및 CI 회귀 게이트 실행용 Python 3.11 컨테이너

```bash
chmod +x run.sh
./run.sh --profile core --profile langfuse-v4 up -d
```

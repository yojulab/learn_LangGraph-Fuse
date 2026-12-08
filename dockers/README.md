# 분산 Docker & Langfuse v4 인프라 가이드 (`dockers/`)

Ch.01 ~ Ch.10 실습을 위한 프로파일 기반 Docker Compose 스택입니다.

## 프로파일 구성
- `--profile core`: 외부 PostgreSQL 16 (`db_paylaw_hr` 체크포인터/인사 감사 DB + `db_langfuse_v4` 자동 초기화)
- `--profile langfuse`: 경량 Langfuse 2 + PostgreSQL 스택 (`http://localhost:3000`)
- `--profile app`: 전 챕터 실습 및 CI 회귀 게이트 실행용 Python 3.12 컨테이너
- 분산 Langfuse v4 (ClickHouse + Redis + MinIO + Langfuse v3 Web/Worker): `docker-compose.langfuse-v4.yml` 오버레이 사용

```bash
chmod +x run.sh
# 경량 풀스택 (Postgres + Langfuse + App)
./run.sh --profile all up -d --build

# 분산 ClickHouse/Redis/MinIO 포함 풀 클러스터
docker compose --env-file .env.docker -f docker-compose.yml -f docker-compose.langfuse-v4.yml --profile core --profile langfuse-v4 up -d
```

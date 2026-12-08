#!/bin/bash
# ============================================================
# PayLaw-Guard Distributed Docker & Langfuse v4 Stack Runner
# 사용법:
#   ./run.sh --profile core up -d
#   ./run.sh --profile core --profile langfuse-v4 up -d
#   ./run.sh --profile all up -d
#   ./run.sh down
# ============================================================
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ ! -f .env.docker ]; then
  echo ">>> [Error] dockers/.env.docker not found." >&2
  exit 1
fi

if docker compose version >/dev/null 2>&1; then
  COMPOSE_CMD="docker compose"
elif command -v docker-compose >/dev/null 2>&1; then
  COMPOSE_CMD="docker-compose"
else
  echo ">>> [Error] Neither 'docker compose' nor 'docker-compose' was found." >&2
  exit 1
fi

echo ">>> [PayLaw-Docker] Executing: ${COMPOSE_CMD} --env-file .env.docker $*"
exec ${COMPOSE_CMD} --env-file .env.docker "$@"

.PHONY: help install test lint dev-up dev-down langfuse-up langfuse-down prod-up prod-down run-api run-ui

help:
	@echo "Available commands:"
	@echo "  make install       - Install dependencies (editable + dev)"
	@echo "  make test          - Run pytest unit & integration tests"
	@echo "  make lint          - Run ruff linter"
	@echo "  make dev-up        - Start dev Docker stack (App + Postgres)"
	@echo "  make langfuse-up   - Start LangFuse Self-Hosted stack"
	@echo "  make prod-up       - Start full production stack"
	@echo "  make run-api       - Run Ch11 FastAPI SSE server locally"
	@echo "  make run-ui        - Run Ch11 Streamlit UI locally"

install:
	pip install -e ".[dev]"

test:
	pytest -v

lint:
	ruff check src chapters tests

dev-up:
	docker compose -f dockers/docker-compose.dev.yml up -d --build

dev-down:
	docker compose -f dockers/docker-compose.dev.yml down

langfuse-up:
	docker compose -f dockers/docker-compose.langfuse.yml up -d

langfuse-down:
	docker compose -f dockers/docker-compose.langfuse.yml down

prod-up:
	docker compose -f dockers/docker-compose.prod.yml up -d --build

prod-down:
	docker compose -f dockers/docker-compose.prod.yml down

run-api:
	uvicorn chapters.ch11_eval_and_deployment.service.api_server:app --reload --port 8000

run-ui:
	streamlit run chapters/ch11_eval_and_deployment/service/ui_client.py --server.port 8501

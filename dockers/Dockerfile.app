ARG BASE_IMAGE=python:3.12-slim
FROM ${BASE_IMAGE}

WORKDIR /app

ENV LANG=ko_KR.UTF-8 \
    LANGUAGE=ko_KR:ko \
    LC_ALL=ko_KR.UTF-8 \
    TZ=Asia/Seoul \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

RUN if ! python -c "import langchain, langgraph, langfuse, fastapi, pydantic, rich" 2>/dev/null; then \
        apt-get update && apt-get install -y --no-install-recommends \
            build-essential curl git libpq-dev postgresql-client \
        && rm -rf /var/lib/apt/lists/*; \
    fi

COPY pyproject.toml README.md config.py ai_provider.py visualizer.py paylaw_core.py ./
COPY chapters ./chapters
COPY datas ./datas
COPY docs ./docs
COPY tests ./tests

RUN if ! python -c "import langchain, langgraph, langfuse, fastapi, pydantic, rich" 2>/dev/null; then \
        pip install --no-cache-dir -e ".[dev,postgres]"; \
    else \
        pip install --no-cache-dir --no-deps --no-build-isolation -e . || true; \
    fi

EXPOSE 8000

CMD ["tail", "-f", "/dev/null"]

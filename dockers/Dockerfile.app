FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md config.py ai_provider.py visualizer.py paylaw_core.py ./
COPY chapters ./chapters
COPY datas ./datas
COPY docs ./docs
COPY tests ./tests

RUN pip install --no-cache-dir -e ".[dev,postgres]"

EXPOSE 8000

CMD ["python", "chapters/ch10_closed_loop_and_cicd_gate/03_cicd_regression_gate.py"]

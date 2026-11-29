FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src:/app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY src ./src
COPY chapters ./chapters
COPY datas ./datas

RUN pip install --no-cache-dir -e ".[postgres]"

EXPOSE 8000 8501

CMD ["uvicorn", "chapters.ch11_eval_and_deployment.service.api_server:app", "--host", "0.0.0.0", "--port", "8000"]

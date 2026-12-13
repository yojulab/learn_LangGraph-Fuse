ARG BASE_IMAGE=python:3.12-slim
FROM ${BASE_IMAGE}

WORKDIR /workspace

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/workspace

COPY pyproject.toml README.md visualizer.py ./
COPY shared ./shared
COPY data ./data
COPY chapters ./chapters
COPY dockers ./dockers

# 캐시된 베이스 이미지(learn_vector_graphrags-app:latest) 사용 시 추가 다운로드 없이 즉시 기동 가능하며,
# 표준 python:3.12-slim 빌드 시에는 pip로 의존성을 설치합니다.
RUN python -c "import fastapi, langchain, langgraph, langfuse, pydantic" >/dev/null 2>&1 \
    || pip install --no-cache-dir -e ".[dev]"

CMD ["uvicorn", "dockers.gateway_service:app", "--host", "0.0.0.0", "--port", "8080"]

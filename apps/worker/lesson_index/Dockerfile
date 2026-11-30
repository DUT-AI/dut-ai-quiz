FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV TZ=Asia/Ho_Chi_Minh \
    PYTHONPATH=/app \
    PATH="/app/.venv/bin:$PATH"
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

COPY pyproject.toml uv.lock ./
RUN uv sync --extra worker-lesson-index --frozen --no-dev --no-install-project --no-cache

COPY core ./core
COPY modules ./modules
COPY apps/__init__.py ./apps/__init__.py
COPY apps/worker/__init__.py ./apps/worker/__init__.py
COPY apps/worker/lesson_index ./apps/worker/lesson_index

CMD ["arq", "apps.worker.lesson_index.arq_tasks.WorkerSettings"]

FROM python:3.12-slim

WORKDIR /app

# System dependencies for archive extraction (libarchive-tools, unar)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libarchive-tools \
    unar \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV TZ=Asia/Ho_Chi_Minh \
    PYTHONPATH=/app \
    PATH="/app/.venv/bin:$PATH"
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --extra worker-evaluate-homework --frozen --no-dev --no-install-project

COPY core ./core
COPY modules ./modules
COPY apps/__init__.py ./apps/__init__.py
COPY apps/worker/__init__.py ./apps/worker/__init__.py
COPY apps/worker/evaluate_homework ./apps/worker/evaluate_homework

CMD ["arq", "apps.worker.evaluate_homework.arq_tasks.WorkerSettings"]

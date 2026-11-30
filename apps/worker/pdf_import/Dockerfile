FROM python:3.12-slim

WORKDIR /app

# System dependencies (build-essential, libgl1, libglib2.0-0 for PaddleOCR/OpenCV)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    build-essential \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV TZ=Asia/Ho_Chi_Minh \
    PYTHONPATH=/app \
    PATH="/app/.venv/bin:$PATH"
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --extra worker-pdf-import --frozen --no-dev --no-install-project

COPY core ./core
COPY modules ./modules
COPY apps/__init__.py ./apps/__init__.py
COPY apps/worker/__init__.py ./apps/worker/__init__.py
COPY apps/worker/pdf_import ./apps/worker/pdf_import

CMD ["arq", "apps.worker.pdf_import.arq_tasks.WorkerSettings"]

FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

ENV TZ=Asia/Ho_Chi_Minh \
    PYTHONPATH=/app \
    PATH="/app/.venv/bin:$PATH"
RUN ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone

COPY pyproject.toml uv.lock ./
RUN uv sync --extra api --frozen --no-dev --no-install-project --no-cache

COPY core ./core
COPY modules ./modules
COPY apps/__init__.py ./apps/__init__.py
COPY apps/api ./apps/api
COPY migrations ./migrations
COPY alembic.ini ./alembic.ini

EXPOSE 8076

CMD ["uvicorn", "apps.api.main:app", "--host", "0.0.0.0", "--port", "8076"]

# Research: Service Dependency Isolation

**Feature**: `019-split-container-dependencies`
**Date**: 2026-11-30

## 1. Current State & Root Cause

Inspection of `pyproject.toml` and `apps/*/pyproject.toml` shows that all four background workers (`worker-evaluate-homework`, `worker-pdf-import`, `worker-hackathon`, `worker-lesson-index`) declare `"dut-ai-quiz-api"` in `[project.dependencies]`. Because `apps/api/pyproject.toml` places all API web-server, auth, PDF, image, and GenAI packages in its top-level `dependencies` list, every worker container inherits:
- Web/API-only packages: `fastapi`, `uvicorn[standard]`, `python-multipart`, `alembic`, `dishka`, `pyjwt`, `python-slugify`
- Heavy domain-specific packages not needed by all workers: `pymupdf`, `pillow`, `google-genai`, `markdown-it-py`

Additionally, AST import scanning across `apps/worker/*` (excluding `test/`) confirms exact per-worker usage:
- `worker-evaluate-homework`: `app.config`, `app.core.datetime_utils`, `app.infrastructure.clients.minio_client`, `app.infrastructure.database`, `app.infrastructure.persistence.models.homework`; third-party: `arq`, `httpx`, `loguru`, `pydantic`, `sqlalchemy`, `py7zr`, `rarfile`, `fitz` (`pymupdf`), `google.genai` (`google-genai`).
- `worker-pdf-import`: `app.config`, `app.core.datetime_utils`, `app.domain.*`, `app.infrastructure.database`, `app.infrastructure.repositories.*`, `app.presentation.schemas.*`; third-party: `arq`, `httpx`, `loguru`, `pydantic`, `redis`, `sqlalchemy`, `PIL` (`pillow`), `google.genai`, `opendataloader_pdf`, `paddleocr`, `paddlepaddle`.
- `worker-hackathon`: `app.config`, `app.domain.entities.*`, `app.infrastructure.database`, `app.infrastructure.persistence.models`; third-party: `arq`, `boto3`, `botocore`, `docker`, `loguru`, `redis`, `sqlalchemy`.
- `worker-lesson-index`: `app.application.services.lesson_chunker` (uses `markdown-it-py`), `app.application.services.lesson_embedding_indexer`, `app.config`, `app.domain.entities.lesson_chunk`, `app.infrastructure.clients.embedding_service`, `app.infrastructure.database`, `app.infrastructure.repositories.*`; third-party: `arq`, `httpx`, `loguru`, `sqlalchemy`.

## 2. Decisions

### Decision 1: Split `dut-ai-quiz-api` dependencies into Shared Core + PEP 621 Optional Extras (`web`, `pdf`, `genai`, `markdown`)
- **Decision**: Keep `dut-ai-quiz-api` as the single shared workspace package, slimming its base `dependencies` to the shared core (`sqlmodel`, `asyncpg`, `httpx`, `pydantic-settings`, `greenlet`, `boto3`, `arq`, `redis`, `loguru`, `pgvector`), and moving service-specific packages into `[project.optional-dependencies]` (`web`, `pdf`, `genai`, `markdown`, plus `all` for convenience).
- **Rationale**:
  - Eliminates all unused web, PDF, OCR, and GenAI packages from worker containers that don't use them.
  - Preserves every existing `from app.*` import path across `apps/api`, `apps/worker/*`, and all test suites without refactoring hundreds of files.
  - Works natively with `uv sync --package dut-ai-quiz-api --extra ... --frozen` and `uv.lock`.
- **Alternatives considered**:
  - *Extract a new `packages/quiz-core` workspace member*: Cleaner boundary long-term, but requires rewriting `app.*` imports across all 4 workers, `apps/api`, `alembic`, `scripts/`, and tests, plus updating all 5 Dockerfiles and `pyproject.toml` workspace config. Deferred as unnecessary churn for the same runtime isolation outcome.

### Decision 2: Declare Worker-Specific Optional Dependencies Directly in Each Worker's `pyproject.toml`
- **Decision**: Each worker depends on `dut-ai-quiz-api` (core only) + `arq` + only the specific packages or extras it actually uses:
  - `worker-evaluate-homework`: `py7zr`, `rarfile`, `pymupdf`, `google-genai`
  - `worker-hackathon`: `docker`
  - `worker-lesson-index`: `markdown-it-py`
  - `worker-pdf-import`: `paddleocr`, `paddlepaddle`, `opendataloader-pdf`, `pillow`, `google-genai` (plus `pymupdf` if needed by shared PDF helpers)
- **Rationale**: Makes each worker's `pyproject.toml` the single auditable source of truth for its container dependencies.
- **Alternatives considered**: Putting worker extras inside `apps/api/pyproject.toml` — rejected because `apps/api` should not know about `docker`, `py7zr`, `rarfile`, or `paddleocr`.

### Decision 3: Guard Transitive Imports in Shared `app` Modules
- **Decision**: Ensure no module imported by workers at startup pulls in `web`-only packages (`fastapi`, `dishka`, `pyjwt`, `alembic`, `python-slugify`).
- **Rationale**: Static grep confirmed `app/infrastructure/clients/dut_ai_manage.py` imports `fastapi.HTTPException`, `app/infrastructure/di/*` imports `dishka`, `app/core/jwt.py` imports `jwt`, and `app/core/string_utils.py` imports `slugify`. None of these are imported by any worker, and `app/infrastructure/__init__.py` / `app/core/__init__.py` must remain free of eager imports of those modules.

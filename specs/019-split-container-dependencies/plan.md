# Implementation Plan: Service Dependency Isolation

**Branch**: `019-split-container-dependencies` | **Date**: 2026-11-30 | **Spec**: [spec.md](file:///home/admin/workplace/projects/dut-ai-quiz/specs/019-split-container-dependencies/spec.md)
**Input**: Feature specification from `/specs/019-split-container-dependencies/spec.md`

## Summary

Separate runtime Python dependencies across `api` and all four `worker-*` containers by slimming `dut-ai-quiz-api` base `dependencies` down to the shared core (`sqlmodel`, `asyncpg`, `greenlet`, `pgvector`, `pydantic-settings`, `httpx`, `boto3`, `arq`, `redis`, `loguru`), moving API-only and feature-specific packages into `[project.optional-dependencies]` (`web`, `pdf`, `genai`, `markdown`), and declaring only required packages/extras per worker `pyproject.toml` and `Dockerfile`.

## Technical Context

**Language/Version**: Python 3.11+ (containers use `python:3.12-slim`)
**Primary Dependencies**: `uv` workspace, Hatchling, FastAPI, Dishka, SQLModel/SQLAlchemy, ARQ, Redis, Boto3
**Storage**: PostgreSQL (`pgvector`), Redis, S3/MinIO
**Testing**: `pytest`, `ruff`
**Target Platform**: Linux Docker containers (`docker-compose.yml`)
**Project Type**: Monorepo (`apps/api`, `apps/worker/*`, `apps/web`)
**Performance Goals**: >=25% combined backend/worker image size reduction; >=30% faster clean builds for non-OCR workers
**Constraints**: Zero changes to `app.*` import paths, API contracts, DB schemas, or local dev `Makefile` workflows
**Scale/Scope**: 5 Python services (`api`, `worker-evaluate-homework`, `worker-hackathon`, `worker-lesson-index`, `worker-pdf-import`), `uv.lock`, and `Makefile`

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- **I. Lightweight DDD**: PASS — `apps/api/app` layer boundaries remain intact; shared `domain/`, `infrastructure/`, and `config.py` stay in one place without duplication.
- **II. Single Source of Truth API Contracts**: PASS — No FastAPI endpoints or Pydantic response schemas are altered.
- **III. Feature-First Frontend Architecture**: PASS — `apps/web` is untouched.
- **IV. Test-Driven Verification & Quality Gates**: PASS — `uv run pytest` and `ruff check` will verify all services and container imports.
- **V. Authority, Timing & In-Memory Computation Separation**: PASS — No runtime authority or state rules affected.

## Project Structure

### Documentation (this feature)

```text
specs/019-split-container-dependencies/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── checklists/
    └── requirements.md
```

### Source Code (files to modify)

```text
apps/api/
├── pyproject.toml                           # Slim base deps; add [project.optional-dependencies] (web, pdf, genai, markdown)
└── Dockerfile                               # uv sync --package dut-ai-quiz-api --all-extras --frozen
apps/worker/
├── worker-evaluate-homework/
│   └── pyproject.toml                       # Add pymupdf, google-genai (alongside py7zr, rarfile, arq)
├── worker-hackathon/
│   └── pyproject.toml                       # Keep only dut-ai-quiz-api, arq, docker
├── worker-lesson-index/
│   └── pyproject.toml                       # Add markdown-it-py (alongside dut-ai-quiz-api, arq)
└── worker-pdf-import/
    └── pyproject.toml                       # Keep paddleocr, paddlepaddle, opendataloader-pdf, pillow; add google-genai
uv.lock                                      # Regenerated via `uv lock`
Makefile                                     # Ensure dev sync installs `--all-packages --all-extras` if applicable
```

## Complexity Tracking

No constitution violations. Choosing PEP 621 `optional-dependencies` on `dut-ai-quiz-api` avoids creating a new workspace package and prevents breaking any existing `app.*` imports across 4 workers and 200+ tests.

# Quickstart & Validation Guide: Modular Core & Delivery Separation

**Feature**: `020-modular-core-refactor` | **Date**: 2026-12-01

This guide documents how to validate the refactored `core/` + `modules/` + `apps/` architecture end-to-end.

---

## Prerequisites

- Python `>=3.11, <3.13` with `uv` installed
- Running PostgreSQL (`pgvector`) and Redis (`make db-up` or Docker Compose)
- `.env` configured at repository root

---

## 1. Environment Sync (Unified Root `.venv`)

```bash
# Install core + all runtime extras + dev tools into root .venv
uv sync --all-extras --group dev
```

---

## 2. Automated Architecture Boundary & Purity Checks

Verify zero forbidden cross-dependencies (`apps/api` ↔ `apps/worker/*`, `modules` → `apps`, `core` → `modules`/`apps`, `domain` → frameworks):

```bash
uv run pytest tests/test_architecture_boundaries.py -v
```

**Expected outcome**: All boundary assertions pass with `0` violations.

---

## 3. Backend Unit & Integration Test Suites

Run the consolidated backend test suite covering `core/`, all `modules/*`, API routes, and worker logic:

```bash
make test
# equivalent to: uv run pytest tests/
```

Run a single domain module test suite without starting FastAPI or ARQ:

```bash
uv run pytest tests/modules/ -v
```

**Expected outcome**: All existing API and worker test suites pass with zero regressions.

---

## 4. Database Migration Integrity Check

Verify Alembic resolves `Base.metadata` across all `modules/*/infrastructure/models/` and stays synchronized with the existing database:

```bash
make alembic-current
uv run alembic check
```

**Expected outcome**: `alembic check` reports no unapplied model-to-schema diffs.

---

## 5. Runtime Smoke Checks (API & Workers)

Start each runtime entrypoint independently from repo root:

```bash
# HTTP API
make api-dev
# Verify OpenAPI & health:
curl -fsS http://127.0.0.1:8000/api/health

# Background Workers (each in separate terminal)
make worker-hackathon
make worker-lesson-index
make worker-evaluate-homework
make worker-pdf-import
```

---

## 6. Frontend Contract Parity & Quality Gates

With `api-dev` running, verify the generated frontend TypeScript contract matches with no breaking changes, and run full repo lint/type checks:

```bash
make generate-api
make type-check
make lint
```

---

## 7. Container Build Verification (Slim Extra Isolation)

Verify each Docker image builds cleanly using its own extra without copying `apps/api` into worker images or installing other workers' heavy dependencies:

```bash
docker compose build api worker-hackathon worker-lesson-index worker-evaluate-homework pdf-worker
```

**Expected outcome**: All 5 backend images build cleanly, and worker images contain only `core/`, `modules/`, and their respective `apps/worker/<name>/` directory.

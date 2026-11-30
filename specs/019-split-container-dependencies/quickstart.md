# Quickstart Validation Guide: Service Dependency Isolation

**Feature**: `019-split-container-dependencies`
**Date**: 2026-11-30

## 1. Lockfile & Local Workspace Verification

1. Regenerate lockfile after updating `pyproject.toml` files:
   ```bash
   uv lock
   ```
2. Sync full dev environment locally and run API + worker tests:
   ```bash
   uv sync --all-packages --all-extras
   cd apps/api && uv run pytest
   cd ../worker/worker-evaluate-homework && uv run pytest
   ```
   Expected: All existing tests pass.

## 2. Container Build & Dependency Isolation Verification

1. Build all Python service images:
   ```bash
   docker compose build api worker-evaluate-homework worker-hackathon worker-lesson-index pdf-worker
   ```
2. Verify excluded packages are NOT installed in isolated worker containers:
   ```bash
   docker run --rm dut-ai-quiz-worker-evaluate-homework uv run python -c "import importlib.util; assert importlib.util.find_spec('fastapi') is None; assert importlib.util.find_spec('paddleocr') is None; print('evaluate-homework isolated OK')"
   docker run --rm dut-ai-quiz-worker-hackathon uv run python -c "import importlib.util; assert importlib.util.find_spec('fastapi') is None; assert importlib.util.find_spec('fitz') is None; print('hackathon isolated OK')"
   docker run --rm dut-ai-quiz-worker-lesson-index uv run python -c "import importlib.util; assert importlib.util.find_spec('fastapi') is None; assert importlib.util.find_spec('fitz') is None; print('lesson-index isolated OK')"
   docker run --rm dut-ai-quiz-pdf-worker uv run python -c "import importlib.util; assert importlib.util.find_spec('fastapi') is None; assert importlib.util.find_spec('docker') is None; print('pdf-worker isolated OK')"
   ```
3. Verify each worker entrypoint imports cleanly without `ModuleNotFoundError`:
   ```bash
   docker run --rm dut-ai-quiz-worker-evaluate-homework uv run python -c "import worker_evaluate_homework.presentation.arq_tasks; print('OK')"
   docker run --rm dut-ai-quiz-worker-hackathon uv run python -c "import worker_hackathon.presentation.arq_tasks; print('OK')"
   docker run --rm dut-ai-quiz-worker-lesson-index uv run python -c "import worker_lesson_index.presentation.arq_tasks; print('OK')"
   docker run --rm dut-ai-quiz-pdf-worker uv run python -c "import worker_pdf_import.presentation.arq_tasks; print('OK')"
   ```
4. Compare image sizes via `docker images "dut-ai-quiz*"` against pre-split baseline.

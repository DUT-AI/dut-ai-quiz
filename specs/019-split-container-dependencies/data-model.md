# Service Dependency Matrix: Service Dependency Isolation

**Feature**: `019-split-container-dependencies`
**Date**: 2026-11-30

## Entities & Ownership

### 1. Shared Core (`dut-ai-quiz-api` base `dependencies`)
Common runtime packages required by `api` and all 4 background workers:
- `sqlmodel>=0.0.22`
- `asyncpg>=0.29`
- `greenlet>=3.0`
- `pgvector>=0.4.0`
- `pydantic-settings>=2.4`
- `httpx>=0.27`
- `boto3>=1.35`
- `arq>=0.26.0`
- `redis>=5.0.1`
- `loguru>=0.7.3`

### 2. Optional Capability Groups (`apps/api/pyproject.toml` `[project.optional-dependencies]`)
| Extra Group | Packages | Consumers |
|-------------|----------|-----------|
| `web` | `fastapi>=0.115`, `uvicorn[standard]>=0.30`, `python-multipart>=0.0.9`, `alembic>=1.13`, `dishka>=1.4.0`, `pyjwt>=2.13.0`, `python-slugify>=8.0.4` | `api` container, local dev |
| `pdf` | `pymupdf>=1.24`, `pillow>=10.0` | `api` container, local dev |
| `genai` | `google-genai>=1.0` | `api` container, local dev |
| `markdown` | `markdown-it-py>=3.0.0` | `api` container, `worker-lesson-index`, local dev |

### 3. Per-Container Dependency Profile
| Container | Base | Extras / Worker-Specific Packages | Excluded Heavy/Unused Packages |
|-----------|------|-----------------------------------|--------------------------------|
| `api` | `dut-ai-quiz-api` | `web`, `pdf`, `genai`, `markdown` | `paddleocr`, `paddlepaddle`, `opendataloader-pdf`, `docker`, `py7zr`, `rarfile` |
| `worker-evaluate-homework` | `dut-ai-quiz-api` | `py7zr`, `rarfile`, `pymupdf`, `google-genai` | `fastapi`, `uvicorn`, `alembic`, `dishka`, `pyjwt`, `pillow`, `paddleocr`, `paddlepaddle`, `opendataloader-pdf`, `docker`, `markdown-it-py` |
| `worker-hackathon` | `dut-ai-quiz-api` | `docker` | `fastapi`, `uvicorn`, `alembic`, `dishka`, `pyjwt`, `pymupdf`, `pillow`, `google-genai`, `paddleocr`, `paddlepaddle`, `opendataloader-pdf`, `py7zr`, `rarfile`, `markdown-it-py` |
| `worker-lesson-index` | `dut-ai-quiz-api` | `markdown-it-py` | `fastapi`, `uvicorn`, `alembic`, `dishka`, `pyjwt`, `pymupdf`, `pillow`, `google-genai`, `paddleocr`, `paddlepaddle`, `opendataloader-pdf`, `docker`, `py7zr`, `rarfile` |
| `worker-pdf-import` | `dut-ai-quiz-api` | `paddleocr`, `paddlepaddle`, `opendataloader-pdf`, `pillow`, `google-genai` | `fastapi`, `uvicorn`, `alembic`, `dishka`, `pyjwt`, `docker`, `py7zr`, `rarfile`, `markdown-it-py` |

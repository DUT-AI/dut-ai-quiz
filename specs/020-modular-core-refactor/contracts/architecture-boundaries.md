# Contracts: Architecture Boundaries, DI Composition & Runtime Interfaces

**Feature**: `020-modular-core-refactor` | **Date**: 2026-12-01

This contract defines the mandatory structural, dependency, dependency-injection, and external interface guarantees enforced across `core/`, `modules/`, and `apps/`.

---

## 1. Static Import Boundary Matrix (Enforced by AST Gate)

| Source Package | Allowed Internal/External Imports | Forbidden Imports |
|---|---|---|
| `core/**` | Python stdlib, infra libs (`sqlalchemy`, `pydantic`, `redis`, `boto3`, `jwt`, `httpx`, `dishka`, `loguru`) | `modules.*`, `apps.*`, `fastapi`, `arq`, `docker`, `paddleocr`, `opendataloader_pdf` |
| `modules/<m>/domain/**` | Python stdlib, `core.exceptions`, `core.utils` | `sqlalchemy`, `sqlmodel`, `fastapi`, `pydantic` (for entities — pure dataclasses/Enums), `arq`, `redis`, `boto3`, `httpx`, `docker`, `apps.*`, `modules.<m>.infrastructure.*` |
| `modules/<m>/application/**` | `core.*`, `modules.<m>.domain.*`, other modules' `domain/interfaces` or `application/dtos`, `pydantic` (DTOs) | `apps.*`, `fastapi`, `arq`, `modules.<m>.infrastructure.*` (except via DI/factories) |
| `modules/<m>/infrastructure/**` | `core.*`, `modules.<m>.domain.*`, `modules.<m>.application.*`, persistence/client libs | `apps.*`, `fastapi` |
| `modules/<m>/di.py` | `dishka`, `core.*`, `modules.<m>.*` | `apps.*`, `fastapi` |
| `apps/api/**` | `core.*`, `modules.*`, `apps.api.*`, `fastapi`, `dishka` | `apps.worker.*` |
| `apps/worker/<w>/**` | `core.*`, `modules.*`, `apps.worker.<w>.*`, `arq` | `apps.api.*`, `fastapi`, `apps.worker.<other_w>.*` |

> **Optional Extra Isolation Rule**: Worker-specific heavy adapters (`opendataloader_pdf`, `paddleocr`, `docker`, `py7zr`, `rarfile`) MUST NOT be imported at top-level in `modules/<m>/__init__.py` or `modules/<m>/di.py` when shared with `apps/api`. Instead, worker-only DI providers or lazy imports live in dedicated `di_worker.py` / worker adapter modules so `apps/api` starts without those optional packages installed.

---

## 2. Dependency Injection Composition Contract

### 2.1 API DI Container (`apps/api/di.py`)

Composes shared `core` providers and API-relevant `modules` providers:

```python
make_async_container(
    DatabaseProvider(),
    StorageProvider(),
    RedisProvider(),
    BusProvider(),
    IdentityProvider(),
    LearningProvider(),
    QuestionBankProvider(),
    PdfImportProvider(),
    AssessmentProvider(),
    HomeworkProvider(),
    HackathonProvider(),
    GamificationProvider(),
    CommentProvider(),
    MediaProvider(),
)
```

### 2.2 Worker Entrypoint Contract (`apps/worker/<worker>/arq_tasks.py`)

Each worker:
1. Imports configuration exclusively from `core.config` and database/storage/cache helpers from `core.*`.
2. Imports domain use cases, repositories, and worker-specific adapters exclusively from `modules.<domain>.*` (or its dedicated `WorkerProvider`).
3. Exposes `WorkerSettings` with the exact same ARQ job function names and queue names (`arq:hackathon`, `arq:lesson-index`, `arq:homework`, `arq:pdf-import`) so queued messages from `apps/api` remain 100% compatible.

---

## 3. Database & Migration Ownership Contract

- `alembic.ini` and `migrations/` reside at the repository root.
- `migrations/env.py` imports `Base` from `core.database.base` and registers all ORM models from every `modules.<domain>.infrastructure.models` module.
- `target_metadata = [Base.metadata]` produces **zero pending schema diffs** against existing PostgreSQL databases (`alembic check` / `alembic current` clean).

---

## 4. External Interface Preservation Contract

1. **HTTP API (`apps/api`)**:
   - All existing route prefixes (`/api/health`, `/api/v1/*`), URL paths, HTTP methods, status codes, `response_model` schemas, error response envelope (`{"is_success": false, "status_code": ..., "detail": ...}`), auth headers/cookies, and CORS rules remain unchanged.
   - `apps/web/types/api.generated.d.ts` generated from `/openapi.json` has zero breaking changes.
2. **ARQ Message Queues (API ↔ Workers)**:
   - Queue names (`hackathon_queue_name`, `lesson_index_queue_name`, `homework_queue_name`, `pdf_import`), job names, and argument signatures remain unchanged.
3. **External Webhooks (Worker/API → Manage)**:
   - Webhook URLs, auth headers (`X-API-Key` / `Authorization`), and JSON payloads emitted by `modules/homework` (`ManageWebhookClient` / `ManageHomeworkSubmissionNotifier`) remain unchanged.

# Implementation Plan: Modular Core & Delivery Separation

**Branch**: `020-modular-core-refactor` | **Date**: 2026-12-01 | **Spec**: [spec.md](file:///Users/nguyenhuynh/Documents/projects/dut-ai-quiz/specs/020-modular-core-refactor/spec.md)

**Input**: Feature specification from `/specs/020-modular-core-refactor/spec.md`

## Summary

Refactor the `dut-ai-quiz` backend from a coupled `apps/api` + `apps/worker/worker-*` workspace (where all 4 ARQ workers depend directly on `dut-ai-quiz-api` and import `app.*` internals) into the modular three-layer architecture established in `dut-ai-data-platform`:

1. **`core/`**: Domain-agnostic shared infrastructure and primitives (`config`, `database`, `security`, `storage`, `cache`, `events`, `exceptions`, `utils`).
2. **`modules/`**: 10 self-contained business domain modules (`identity`, `learning`, `question_bank`, `pdf_import`, `assessment`, `homework`, `hackathon`, `gamification`, `comment`, `media`), each owning `domain/`, `application/`, `infrastructure/`, and `di.py`.
3. **`apps/`**: Thin delivery/runtime entrypoints (`apps/api` for FastAPI HTTP/SSE, `apps/worker/{evaluate_homework,hackathon,lesson_index,pdf_import}` for ARQ background jobs, plus untouched `apps/web` Next.js frontend) that depend strictly on `core/` and `modules/`, with zero cross-dependencies between `apps/api` and `apps/worker/*` or between sibling workers.

Packaging uses a unified root `pyproject.toml` (`packages = ["core", "modules", "apps"]`) with per-runtime `[project.optional-dependencies]` extras (`api`, `worker-evaluate-homework`, `worker-hackathon`, `worker-lesson-index`, `worker-pdf-import`) so local development uses one root `.venv` while Docker images remain slim and isolated.

## Technical Context

**Language/Version**: Python `>=3.11, <3.13` (Docker runtime: `python:3.12-slim`), managed via `uv`  
**Primary Dependencies**: FastAPI, Dishka, SQLAlchemy 2.0 (asyncpg), SQLModel/Pydantic v2, Alembic, ARQ + Redis, Boto3 (MinIO/S3), HTTPX, PyJWT, Loguru; worker-specific optional extras (`docker`, `py7zr`/`rarfile`, `paddleocr`/`paddlepaddle`/`opendataloader-pdf`)  
**Storage**: PostgreSQL (`pgvector/pgvector:pg16`), Redis 7, S3/MinIO object storage (zero schema/data changes)  
**Testing**: `pytest`, `pytest-asyncio`, `ruff`, plus static AST architectural boundary tests (`tests/test_architecture_boundaries.py`)  
**Target Platform**: Linux Docker containers (`docker-compose.yml` + Traefik) and macOS/Linux local development  
**Project Type**: Multi-runtime modular monorepo backend (`core/` + `modules/` + `apps/api` + `apps/worker/*`) + Next.js frontend (`apps/web`)  
**Performance Goals**: Zero runtime/startup overhead; preserve existing HTTP latency, DB connection pool sizing (`pool_size=20`, `max_overflow=40`), and slim per-service container builds  
**Constraints**: Zero breaking changes to `apps/web` OpenAPI contract, ARQ queue names/payloads, Manage webhook payloads, or existing PostgreSQL Alembic revision history; workers must not pull `fastapi` or sibling worker heavy ML/Docker libraries  
**Scale/Scope**: ~44 API test files + 4 worker test files; 21 API router modules; 4 ARQ workers; 22+ ORM tables consolidated into 10 domain modules and 1 shared `core` package

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Pre-Design Check | Post-Design Check & Alignment |
|---|---|---|
| **I. Lightweight DDD** | PASS — Target architecture directly strengthens layer separation across `domain/`, `application/`, `infrastructure/`, and `presentation/` (`apps/`). | **PASS** — `modules/<domain>/` isolates pure `domain/`, `application/` (`use_cases`, `services`, `dtos`), and `infrastructure/` (`models`, `repositories`, `adapters`), while `apps/api/` owns HTTP `routers/` + `schemas/` and `apps/worker/*/` owns ARQ `arq_tasks.py`. |
| **II. Single Source of Truth API Contracts** | PASS — External HTTP routes, Pydantic `response_model` schemas, and `/openapi.json` contract are preserved verbatim. | **PASS** — `apps/api/schemas/*` and `apps/api/routers/*` maintain identical route paths, `response_model` definitions, and OpenAPI schema generation (`make generate-api`). Internal worker/use-case DTOs are cleanly decoupled into `modules/*/application/dtos/`. |
| **III. Feature-First Frontend Architecture** | PASS — `apps/web/` is out of scope for structural edits and remains unchanged. | **PASS** — Only `make generate-api` + `make type-check` verification runs against `apps/web/` to prove zero contract drift. |
| **IV. Test-Driven Verification & Quality Gates** | PASS — All existing `pytest` suites, `ruff`, and pre-commit hooks will be updated and verified at each milestone. | **PASS** — Consolidated `tests/` includes all existing 44 API + 4 worker test suites plus `tests/test_architecture_boundaries.py` AST purity/boundary gate. `Makefile` and `.githooks/pre-commit` updated to cover `core modules apps tests`. |
| **V. Authority, Timing & In-Memory Computation Separation** | PASS — Server timing authority, grace periods, idempotency, and DB schema invariance are preserved. | **PASS** — Existing business logic in `assessment`, `gamification`, and `homework` is relocated without altering scoring, timing cutoffs, or database tables (`alembic check` clean). |

*Gate Result*: **PASS** — No constitution violations. (Note: Technology Standards references `apps/api` and `apps/worker` paths in `.githooks` / `Makefile`; those scripts will be updated to include `core/`, `modules/`, `apps/`, and `tests/`.)

## Project Structure

### Documentation (this feature)

```text
specs/020-modular-core-refactor/
├── spec.md                              # Feature specification (/speckit-specify)
├── plan.md                              # This implementation plan (/speckit-plan)
├── research.md                          # Phase 0 architectural decisions & analysis
├── data-model.md                        # Phase 1 core/module/app ownership map
├── quickstart.md                        # Phase 1 validation & smoke-test guide
├── checklists/
│   └── requirements.md                  # Spec validation checklist
└── contracts/
    └── architecture-boundaries.md       # Static AST boundary, DI, Alembic & runtime contracts
```

### Source Code (repository root)

```text
dut-ai-quiz/
├── pyproject.toml                       # Unified root package (packages = ["core", "modules", "apps"]) + service extras
├── uv.lock                              # Single unified lockfile
├── alembic.ini                          # Root Alembic config (migrated from apps/api/alembic.ini)
├── Makefile                             # Updated targets: core, modules, apps, tests, root alembic
├── docker-compose.yml                   # Updated build targets using unified root context + service extras
├── migrations/                          # Migrated from apps/api/alembic/ (preserving all revisions)
│   ├── env.py                           # Imports core.database.base.Base + all modules.*.infrastructure.models
│   └── versions/
│
├── core/                                # Shared Foundation Layer (zero domain/app imports)
│   ├── __init__.py
│   ├── config/                          # Strictly scoped Pydantic settings (no compatibility `settings` shim)
│   │   ├── __init__.py
│   │   ├── app.py                       # AppSettings (app_settings)
│   │   ├── database.py                  # DatabaseSettings (db_settings)
│   │   ├── redis.py                     # RedisSettings (redis_settings)
│   │   ├── s3.py                        # S3Settings (s3_settings)
│   │   ├── auth.py                      # AuthSettings (auth_settings)
│   │   ├── manage.py                    # ManageSettings (manage_settings)
│   │   ├── ai.py                        # AISettings (ai_settings)
│   │   ├── homework.py                  # HomeworkSettings (homework_settings)
│   │   ├── sandbox.py                   # SandboxSettings (sandbox_settings)
│   │   ├── queues.py                    # QueueSettings (queue_settings)
│   │   └── pdf.py                       # PdfSettings (pdf_settings)
│   ├── database/
│   │   ├── __init__.py
│   │   ├── base.py                      # DeclarativeBase
│   │   ├── session.py                   # engine, AsyncSessionLocal, get_session, DatabaseProvider
│   │   ├── uow.py                       # IUnitOfWork protocol
│   │   └── unit_of_work.py              # SqlAlchemyUnitOfWork
│   ├── security/
│   │   ├── __init__.py
│   │   ├── jwt.py                       # create_access_token, decode_access_token
│   │   └── auth_types.py                # UserContext, UserRole, SystemPermission, UserSource
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── interface.py                 # IS3Client
│   │   ├── minio_client.py              # MinioClient
│   │   └── di.py                        # StorageProvider
│   ├── cache/
│   │   ├── __init__.py
│   │   └── redis.py                     # Redis client factory + RedisProvider
│   ├── events/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── bus.py                       # EventBus
│   │   ├── simple_bus.py                # SimpleEventBus
│   │   └── di.py                        # BusProvider
│   ├── exceptions/
│   │   ├── __init__.py
│   │   └── base.py                      # AppException hierarchy
│   └── utils/
│       ├── __init__.py
│       ├── datetime_utils.py
│       ├── string_utils.py
│       └── youtube.py
│
├── modules/                             # Self-Contained Business Domain Modules
│   ├── __init__.py
│   ├── identity/                        # Users, RBAC, AuthSessions, Google OAuth, Manage client & cache
│   │   ├── __init__.py
│   │   ├── di.py                        # IdentityProvider
│   │   ├── domain/                      # entities.py, interfaces.py
│   │   ├── application/                 # dtos/, services/, use_cases/ (auth, me)
│   │   └── infrastructure/              # models/, repositories/, adapters/ (oauth, manage, cache, token)
│   ├── learning/                        # Course Modules, Lessons, Videos, EssayQuestions, Chunks, Indexing
│   │   ├── __init__.py
│   │   ├── di.py                        # LearningProvider
│   │   ├── domain/
│   │   ├── application/                 # dtos/, services/ (chunker, indexer, scheduler), use_cases/
│   │   └── infrastructure/              # models/, repositories/, adapters/ (embedding, rerank, arq queue)
│   ├── question_bank/                   # Questions, Tags, QuestionEmbeddingService
│   │   ├── __init__.py
│   │   ├── di.py                        # QuestionBankProvider
│   │   ├── domain/
│   │   ├── application/
│   │   └── infrastructure/
│   ├── pdf_import/                      # ImportSession, AI/Legacy PDF parsing, review & commit
│   │   ├── __init__.py
│   │   ├── di.py                        # PdfImportProvider
│   │   ├── di_worker.py                 # Lazy worker-only provider (AIPdfParserStrategy)
│   │   ├── domain/
│   │   ├── application/                 # dtos/ (ParsedQuestionPreview), services/, use_cases/ (API + ProcessPdfImportUseCase)
│   │   └── infrastructure/              # models/, repositories/, adapters/ (arq queue, ai_pdf_parser)
│   ├── assessment/                      # Exams, ExamQuestions, Attempts, Answers, FocusEvents, Scoring
│   │   ├── __init__.py
│   │   ├── di.py                        # AssessmentProvider
│   │   ├── domain/                      # entities, value_objects (ShuffledExam), events, exceptions, interfaces
│   │   ├── application/                 # handlers/ (AttemptViolationHandler), services/ (ScoringService), use_cases/
│   │   └── infrastructure/              # models/, repositories/
│   ├── homework/                        # Homework, Submissions, Fingerprints, LLM Grading, Manage Webhook
│   │   ├── __init__.py
│   │   ├── di.py                        # HomeworkProvider
│   │   ├── di_worker.py                 # HomeworkWorkerProvider (LLM/archive/grading engine)
│   │   ├── domain/                      # entities, retry policy, fingerprints, errors, interfaces
│   │   ├── application/                 # dtos/, use_cases/ (submit/API + evaluate/register/retry_stale)
│   │   └── infrastructure/              # models/, repositories/, adapters/ (arq, archive_reader, llm_clients, gemini_engine, manage_webhook/notifier)
│   ├── hackathon/                       # Hackathons, Tasks, Teams, Registrations, Submissions, Sandbox, Leaderboard
│   │   ├── __init__.py
│   │   ├── di.py                        # HackathonProvider
│   │   ├── di_worker.py                 # HackathonWorkerProvider (DockerSandbox, CsvEvaluator)
│   │   ├── domain/                      # entities, value_objects, services/, interfaces/
│   │   ├── application/                 # dtos/, services/ (leaderboard), use_cases/ (CRUD + team + submit + evaluate_submission)
│   │   └── infrastructure/              # models/, repositories/, adapters/ (minio, redis pubsub/cancel/cache, arq, docker_sandbox, csv_evaluator)
│   ├── gamification/                    # GameSessions, GameAnswers, Item Strategies, Game Leaderboard
│   │   ├── __init__.py
│   │   ├── di.py                        # GamificationProvider
│   │   ├── domain/
│   │   ├── application/                 # dtos/, services/ (game_hydration, game_items/*), use_cases/
│   │   └── infrastructure/              # models/, repositories/, adapters/ (game_leaderboard_cache)
│   ├── comment/                         # Comments & CommentReactions
│   │   ├── __init__.py
│   │   ├── di.py                        # CommentProvider
│   │   ├── domain/
│   │   ├── application/
│   │   └── infrastructure/
│   └── media/                           # File/Image upload use cases
│       ├── __init__.py
│       ├── di.py                        # MediaProvider
│       └── application/
│
├── apps/
│   ├── api/                             # Thin FastAPI HTTP Delivery Application
│   │   ├── __init__.py
│   │   ├── Dockerfile                   # Multi-stage: uv sync --extra api; COPY core modules apps/api
│   │   ├── main.py                      # FastAPI app, lifespan, CORS, routers, OpenAPI
│   │   ├── di.py                        # Composes core + modules DI providers
│   │   ├── deps.py                      # FastAPI auth/RBAC Depends wrappers (uses core.security)
│   │   ├── abac.py                      # HTTP ownership helpers
│   │   ├── exceptions.py                # FastAPI exception handlers (maps core.exceptions)
│   │   ├── routers/                     # All 21 FastAPI routers
│   │   └── schemas/                     # All HTTP request/response Pydantic schemas
│   ├── worker/                          # Thin ARQ Background Worker Applications (no cross-app imports)
│   │   ├── __init__.py
│   │   ├── evaluate_homework/
│   │   │   ├── __init__.py
│   │   │   ├── Dockerfile               # Multi-stage: uv sync --extra worker-evaluate-homework; COPY core modules apps/worker/evaluate_homework
│   │   │   ├── arq_tasks.py             # ARQ WorkerSettings + cron + job wiring via modules.homework
│   │   │   └── scripts/retry_context_failures.py
│   │   ├── hackathon/
│   │   │   ├── __init__.py
│   │   │   ├── Dockerfile               # Multi-stage: uv sync --extra worker-hackathon; COPY core modules apps/worker/hackathon
│   │   │   └── arq_tasks.py             # ARQ WorkerSettings + job wiring via modules.hackathon
│   │   ├── lesson_index/
│   │   │   ├── __init__.py
│   │   │   ├── Dockerfile               # Multi-stage: uv sync --extra worker-lesson-index; COPY core modules apps/worker/lesson_index
│   │   │   └── arq_tasks.py             # ARQ WorkerSettings + job wiring via modules.learning
│   │   └── pdf_import/
│   │       ├── __init__.py
│   │       ├── Dockerfile               # Multi-stage: uv sync --extra worker-pdf-import; COPY core modules apps/worker/pdf_import
│   │       └── arq_tasks.py             # ARQ WorkerSettings + job wiring via modules.pdf_import
│   └── web/                             # Next.js Frontend (unchanged)
│
├── scripts/                             # Standalone CLI scripts updated to import core.* & modules.*
└── tests/                               # Unified test suite at repo root
    ├── conftest.py
    ├── test_architecture_boundaries.py  # Automated AST boundary & purity verification
    ├── core/                            # Core unit tests
    ├── modules/                         # Isolated per-domain module tests (no FastAPI/ARQ needed)
    ├── api/                             # HTTP router & API integration tests (from apps/api/test/)
    └── workers/                         # Worker wiring/smoke tests (from apps/worker/*/test/)
```

**Structure Decision**: Adopted the exact `core/` + `modules/` + `apps/` + root `migrations/` + root `tests/` layout from `dut-ai-data-platform` (documented in [research.md](file:///Users/nguyenhuynh/Documents/projects/dut-ai-quiz/specs/020-modular-core-refactor/research.md) and [data-model.md](file:///Users/nguyenhuynh/Documents/projects/dut-ai-quiz/specs/020-modular-core-refactor/data-model.md)). Delivery runtimes (`apps/api` and the 4 workers under `apps/worker/`) are strictly isolated transport shells with zero shared code inside `apps/`.

## Phased Migration Strategy

To keep the repository buildable and tests passing at every step:

1. **Phase A — Foundation & Tooling Setup**:
   - Create `core/` (`config`, `database`, `security`, `storage`, `cache`, `events`, `exceptions`, `utils`).
   - Update root `pyproject.toml` (`packages = ["core", "modules", "apps"]` + runtime extras) and sync unified `.venv` + `uv.lock`.
   - Move `apps/api/alembic.ini` & `apps/api/alembic/` to root `alembic.ini` & `migrations/` (temporarily supporting both old and new model registrations until all models move).
   - Add `tests/test_architecture_boundaries.py` to continuously validate boundaries during migration.

2. **Phase B — Worker-Shared Domain Modules First (Severing API ↔ Worker Coupling)**:
   - Migrate `identity` (needed by `homework` Manage webhook/user models and `api`).
   - Migrate `learning` + `apps/worker/lesson_index/` (severs `worker-lesson-index -> app.*`).
   - Migrate `question_bank` + `pdf_import` + `apps/worker/pdf_import/` (severs `worker-pdf-import -> app.*` including removing `app.presentation.schemas` dependency).
   - Migrate `homework` + `apps/worker/evaluate_homework/` (severs `worker-evaluate-homework -> app.*` and unifies `ManageWebhookClient` + `ManageHomeworkSubmissionNotifier`).
   - Migrate `hackathon` + `apps/worker/hackathon/` (severs `worker-hackathon -> app.*`).

3. **Phase C — Remaining API Domain Modules & Thin API Shell**:
   - Migrate `assessment`, `gamification`, `comment`, `media` into `modules/`.
   - Slim `apps/api/` to `main.py`, `di.py`, `deps.py`, `abac.py`, `exceptions.py`, `routers/`, and `schemas/`; remove legacy `apps/api/app/` and old nested `apps/worker/worker-*/` directories.

4. **Phase D — Containers, Scripts, Quality Gates & Full Verification**:
   - Update all 5 Dockerfiles (multi-stage, `uv sync --extra ...`, copying only `core/`, `modules/`, and the single target `apps/<service>/`), `docker-compose.yml`, `Makefile`, `scripts/*`, `.githooks/pre-commit`, `pyrightconfig.json`, `pyrefly.toml`.
   - Consolidate all tests under `tests/` and run full verification (`pytest`, `ruff`, `alembic check`, `make generate-api`, `make type-check`, `docker compose build`).

## Complexity Tracking

> No Constitution violations exist. The table below documents the single structural trade-off explicitly evaluated during planning.

| Decision | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Separate `di_worker.py` (or lazy adapters) for `pdf_import`, `homework`, and `hackathon` | Prevents `apps/api` startup from importing worker-only heavy packages (`opendataloader_pdf`, `paddleocr`, `docker`, `py7zr`) while keeping all domain logic inside `modules/` | Putting all DI bindings in a single `di.py` would force `apps/api` to install ML/Docker dependencies in its container image |

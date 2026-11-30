# Research: Modular Core & Delivery Separation

**Feature**: `020-modular-core-refactor` | **Date**: 2026-12-01  
**Reference Repo**: `../dut-ai-data-platform` (`core/`, `modules/`, `apps/`, `migrations/`, `tests/`)

## 1. Current State Analysis (`dut-ai-quiz`)

Inspection of `dut-ai-quiz` reveals the exact coupling points motivating this refactoring:

1. **Direct Package Coupling (`apps/worker/*` → `dut-ai-quiz-api`)**:
   - All four worker `pyproject.toml` files (`worker-evaluate-homework`, `worker-hackathon`, `worker-lesson-index`, `worker-pdf-import`) declare `"dut-ai-quiz-api"` as a workspace dependency (`[tool.uv.sources] dut-ai-quiz-api = { workspace = true }`).
   - All four worker `Dockerfile`s run `COPY apps/api ./apps/api` before running the worker.
2. **Source Import Coupling (`apps/worker/*` → `app.*`)**:
   - `worker-evaluate-homework`: imports `app.config`, `app.core.datetime_utils`, `app.infrastructure.database`, `app.infrastructure.clients.minio_client`, `app.infrastructure.persistence.models.{homework, lesson, user}`, `app.domain.entities.homework`, `app.infrastructure.services.manage_webhook`, `app.infrastructure.repositories.homeworks` (in tests).
   - `worker-hackathon`: imports `app.config`, `app.infrastructure.database`, `app.domain.entities.{hackathon, submission}`, `app.infrastructure.persistence.models`.
   - `worker-lesson-index`: imports `app.config`, `app.infrastructure.database`, `app.domain.entities.lesson_chunk`, `app.application.services.{lesson_chunker, lesson_embedding_indexer}`, `app.infrastructure.clients.embedding_service`, `app.infrastructure.repositories.{lesson_chunks, lessons}`.
   - `worker-pdf-import`: imports `app.config`, `app.core.datetime_utils`, `app.infrastructure.database`, `app.domain.entities.{import_session, question}`, `app.domain.interfaces.*`, `app.domain.value_objects`, `app.infrastructure.repositories.*`, AND even `app.presentation.schemas.{pdf_import, questions}` (HTTP presentation schemas leaking into worker service).
3. **Split Business Logic**:
   - Homework submission lives in `apps/api/app/application/use_cases/homeworks/`, while homework grading, retry policies, LLM clients, archive reading, and Manage notification live in `apps/worker/worker-evaluate-homework/worker_evaluate_homework/`.
   - Hackathon CRUD, teams, registrations, and submission queueing live in `apps/api/`, while hackathon evaluation, CSV scoring, Docker sandbox, and Redis event publishing live in `apps/worker/worker-hackathon/`.
   - PDF import session/review/commit live in `apps/api/`, while `ProcessPdfImportUseCase` and `AIPdfParserStrategy` live in `apps/worker/worker-pdf-import/`.
4. **Monolithic `apps/api/app` Layout**:
   - Persistence models, repositories, domain entities, use cases, DI wiring, config, DB engine, and Alembic migrations all live under `apps/api/`.

---

## 2. Architectural Decisions

### Decision 1: Packaging & Python Environment Strategy

- **Decision**: Adopt `dut-ai-data-platform`'s **Unified Root Package + Service Extras** pattern in root `pyproject.toml` (`packages = ["core", "modules", "apps"]`) with `[project.optional-dependencies]` per runtime (`api`, `worker-evaluate-homework`, `worker-hackathon`, `worker-lesson-index`, `worker-pdf-import`), paired with `PYTHONPATH="/app"` in multi-stage Dockerfiles (`uv sync --extra <service> --frozen --no-dev --no-install-project`).
- **Rationale**:
  - Allows top-level `core/` and `modules/` folders at repo root matching `dut-ai-data-platform` 1-to-1 (`from core...`, `from modules...`, `from apps.api...`, `from apps.worker...`).
  - Eliminates 5 nested `pyproject.toml` workspace definitions while **preserving slim Docker images**: `api` does not install `paddleocr`/`paddlepaddle`/`docker`, and `worker-hackathon` does not install `paddlepaddle` or `fastapi`.
  - Unifies local development into a single `.venv` and `uv.lock` at repo root (`uv sync --all-extras --group dev`), simplifying `pytest`, `ruff`, `alembic`, and IDE type resolution (`pyrightconfig.json`, `pyrefly.toml`).
- **Alternatives Considered**:
  - *Keep `uv` workspace with separate `core/pyproject.toml` and `modules/pyproject.toml`*: Rejected because flat top-level `core/` + `modules/` packages either require nested folders (`core/core/`) or custom hatch wheel source mapping, and add maintenance overhead across 7 `pyproject.toml` files without providing stronger runtime isolation than extras-based multi-stage Docker builds.

### Decision 2: `core/` Foundation Layer Structure

- **Decision**: Extract all domain-agnostic infrastructure and shared primitives from `apps/api/app/` into root `core/`:
  - `core/config/`: Split monolithic `Settings` into strictly scoped Pydantic settings classes (`app.py` → `app_settings`, `database.py` → `db_settings`, `redis.py` → `redis_settings`, `s3.py` → `s3_settings`, `auth.py` → `auth_settings`, `manage.py` → `manage_settings`, `ai.py` → `ai_settings`, `homework.py` → `homework_settings`, `sandbox.py` → `sandbox_settings`, `pdf.py` → `pdf_settings`, `queues.py` → `queue_settings`) exported from `core/config/__init__.py` — with **no** monolithic compatibility `settings` facade. Every consumer imports only the scoped config it owns while reading the exact same `.env` keys.
  - `core/database/`: `base.py` (`Base`), `session.py` (`engine`, `AsyncSessionLocal`, `get_session`, `DatabaseProvider`), `uow.py` (`IUnitOfWork`), `unit_of_work.py` (`SqlAlchemyUnitOfWork`).
  - `core/security/`: `jwt.py` (`create_access_token`, `decode_access_token`), `auth_types.py` (`UserContext`, `UserRole`, `SystemPermission`, `UserSource`, `normalize_role`, `resolve_permissions_for_roles` — pure Python/Pydantic types without FastAPI dependency).
  - `core/storage/`: `interface.py` (`IS3Client`), `minio_client.py` (`MinioClient`), `di.py` (`StorageProvider`).
  - `core/cache/`: `redis.py` (`create_redis_client`, `RedisProvider`).
  - `core/events/`: `base.py`, `bus.py` (`EventBus`), `simple_bus.py` (`SimpleEventBus`), `di.py` (`BusProvider`).
  - `core/exceptions/`: `base.py` (`AppException` hierarchy — pure Python with HTTP-agnostic status metadata or domain exception classes).
  - `core/utils/`: `datetime_utils.py`, `string_utils.py`, `youtube.py`.
- **Rationale**: Mirrors `dut-ai-data-platform/core/` 1-to-1, eliminates god-object configuration coupling, keeps `core/` 100% free of FastAPI/ARQ/domain knowledge, and ensures API and all workers share identical DB pool/session, Redis, S3, JWT, and datetime behavior.
- **Alternatives Considered**:
  - *Keep a monolithic `settings` compatibility facade*: Rejected per architecture cleanliness & Constitution principle against untested compatibility shims — each module and runtime should declare explicit, narrow configuration dependencies.

### Decision 3: Domain Module Granularity (`modules/`)

- **Decision**: Organize business domains into **9 cohesive modules** under `modules/`, avoiding naming collision with `modules/module` (`learning` covers `Module` + `Lesson`):
  1. `modules/identity/` — Users, Roles/Permissions (RBAC), Auth Sessions, Refresh Tokens, Google OAuth client, DUT-AI Manage client & cache, Profile cache, Token service, auth/me/external use cases.
  2. `modules/learning/` — Course Modules (`Module`), Lessons (`Lesson`), Videos (`LessonVideo`), Essay Questions (`LessonEssayQuestion`), Semantic Chunks (`LessonChunk`), `LessonChunker`, `LessonEmbeddingIndexer`, `LessonIndexScheduler`, embedding & rerank services, lesson index queue interface/adapter.
  3. `modules/question_bank/` — Questions (`Question`), Tags (`Tag`), `QuestionEmbeddingService`, question/tag DTOs, repositories, and CRUD/search use cases.
  4. `modules/pdf_import/` — `ImportSession`, `IPdfParserStrategy`, `PdfParserService`, `PDFAIParserService`, `AIPdfParserStrategy` (moved from `worker-pdf-import`), `ProcessPdfImportUseCase`, `ImportSession` API review/commit use cases, `IPdfImportQueue` & `ArqPdfImportQueue`, pure application DTOs (`ParsedQuestionPreview`, `QuestionOptionDTO` replacing imports from `app.presentation.schemas`).
  5. `modules/assessment/` — `Exam`, `ExamQuestion`, `Attempt`, `AttemptAnswer`, `FocusEvent`, `AttemptViolationEvent` & `AttemptViolationHandler`, `ScoringService`, `ShuffledExam`, exam/attempt/stats/rescore/review use cases.
  6. `modules/homework/` — `Homework`, `HomeworkSubmission`, `HomeworkSubmissionFingerprint`, `GradingRetryPolicy`, `HomeworkGradingEngine`, `LLMClients` (Gemini/OpenAI), `ArchiveReader`, `ManageHomeworkSubmissionNotifier` & `ManageWebhookClient`, `SubmitHomeworkUseCase`, `EvaluateHomeworkSubmissionUseCase`, `RegisterHomeworkUseCase`, `RetryStaleHomeworkUseCase`, `IHomeworkEvaluationQueue` & `ArqHomeworkEvaluationQueue`.
  7. `modules/hackathon/` — `Hackathon`, `HackathonTask`, `HackathonTeam`, `HackathonRegistration`, `HackathonSubmission`, `HackathonLeaderboardService`, `EvaluateHackathonSubmissionUseCase`, `DockerSandbox`, `CsvEvaluator`, `RedisCancellation`, `MinIOHackathonSubmissionStore`, `RedisHackathonEventPublisher`/`Subscriber`, `ISubmissionQueue` & `ArqSubmissionQueue`, CRUD/team/registration/submission use cases.
  8. `modules/gamification/` — `GameSession`, `GameSessionAnswer`, `GameHydrationService`, `GameItemStrategies` (`Microscope`, `TimeFreeze`, `TurnBuff`, `GameItemRegistry`), `GameLeaderboardCache`, game session & leaderboard use cases.
  9. `modules/comment/` — `Comment`, `CommentReaction`, comment & reaction repositories and use cases.
  10. *(Shared Media/Uploads)* `modules/media/` (or lightweight upload use case in `core/storage` + `modules/media/`): Upload presign/direct upload use cases (`uploads/`). Keeping `modules/media/` keeps `modules/` 100% consistent (10 modules total, every business feature in `modules/`).
- **Rationale**: Grouping `Exam` + `Attempt` in `assessment` and `Module` + `Lesson*` in `learning` matches natural aggregate boundaries while eliminating circular cross-module references. Every worker capability (`homework`, `hackathon`, `learning` indexing, `pdf_import`) now lives completely inside its domain module!
- **Alternatives Considered**:
  - *Micro-modules per DB table (e.g., separate `exams/`, `attempts/`, `tags/`, `modules/`, `lessons/`)*: Rejected because `attempts` directly reads `exam_questions` and `exams`, `lessons` owns `modules` parent relationship, causing excessive cross-module boilerplate.
  - *Coarse 3-module split (`lms`, `grading`, `hackathon`)*: Rejected because `lms` would become another mini-monolith. 9-10 domain modules strike the exact balance seen in `dut-ai-data-platform` (9 modules).

### Decision 4: Standardized Internal Layout of Each Module

- **Decision**: Standardize all modules on `dut-ai-data-platform`'s Clean/DDD structure (`snapshot`/`workflow` pattern):
  ```text
  modules/<domain>/
  ├── __init__.py
  ├── di.py                    # Dishka Provider(s) for this domain
  ├── domain/
  │   ├── __init__.py
  │   ├── entities.py          # Pure Python domain entities / dataclasses / value objects
  │   ├── value_objects.py     # (optional, if large)
  │   ├── exceptions.py        # Domain-specific exceptions extending core.exceptions
  │   ├── interfaces.py        # Protocol / ABC definitions for repos, queues, external clients
  │   └── services/            # Pure domain services (no SQLAlchemy/FastAPI)
  ├── application/
  │   ├── __init__.py
  │   ├── dtos/                # Pure Pydantic/dataclass DTOs for UseCase I/O
  │   ├── handlers/            # Domain event handlers (e.g., AttemptViolationHandler)
  │   ├── services/            # Application orchestration services
  │   └── use_cases/           # Granular UseCase interactors (execute(...))
  └── infrastructure/
      ├── __init__.py
      ├── models/              # SQLAlchemy ORM models (inheriting core.database.base.Base)
      ├── repositories/        # SQLAlchemy repository implementations
      └── adapters/            # External clients, Redis caches, ARQ queue producers, S3 stores, sandboxes
  ```
- **Rationale**: Strictly separates pure `domain/` (testable with zero framework dependencies), `application/` (use cases & DTOs), and `infrastructure/` (SQLAlchemy, Redis, ARQ, HTTP, Docker, LLM). Note: HTTP FastAPI routers and HTTP request/response schemas stay in `apps/api/` (thin delivery layer). ARQ `WorkerSettings` and task bindings stay in `apps/worker/<name>/` (thin delivery layer).

### Decision 5: Cross-Module Dependencies & Shared Boundaries

- **Decision**: When one domain module needs data or behavior from another (e.g., `assessment` needs `Question` or `Lesson`; `homework` needs `Lesson` or `User`; `learning` indexing needs `EmbeddingService`), modules depend ONLY on:
  1. `core/*` shared abstractions, and/or
  2. Another module's public `domain/interfaces` / `application/dtos` (or a dedicated Gateway/Interface in the consuming module's `domain/interfaces.py` implemented in `infrastructure/` — matching `modules/snapshot/infrastructure/gateways/` in `dut-ai-data-platform`).
  - Modules MUST NEVER import from `apps.*`.
  - `apps/api` routers depend on module `use_cases` and `application/dtos` (injected via Dishka `Container`), mapping `apps/api/schemas/*` HTTP contracts ↔ module DTOs/entities.
  - `apps/worker/*` `arq_tasks.py` depend on module `use_cases` and `di.py` (or compose Dishka container / factories per worker), never importing `apps/api`.

### Decision 6: Worker Package Naming & Entrypoints

- **Decision**: Keep `apps/worker/` containing clean Python subpackages without hyphens so they are directly importable from repo root `apps.worker.*`:
  - `apps/worker/evaluate_homework/` (`arq_tasks.py` -> `apps.worker.evaluate_homework.arq_tasks.WorkerSettings`, plus `scripts/retry_context_failures.py`, `Dockerfile`)
  - `apps/worker/hackathon/` (`arq_tasks.py` -> `apps.worker.hackathon.arq_tasks.WorkerSettings`, `Dockerfile`)
  - `apps/worker/lesson_index/` (`arq_tasks.py` -> `apps.worker.lesson_index.arq_tasks.WorkerSettings`, `Dockerfile`)
  - `apps/worker/pdf_import/` (`arq_tasks.py` -> `apps.worker.pdf_import.arq_tasks.WorkerSettings`, `Dockerfile`)
- **Rationale**: Matches `apps.api.main:app` naming consistency, eliminates nested redundant folders (`worker-hackathon/worker_hackathon/presentation/arq_tasks.py`), and updates `Makefile`, `docker-compose.yml`, and `scripts/start-worker.*` cleanly in one pass.
- **Alternatives Considered**:
  - *Keep `apps/worker/worker-*/worker_*/presentation/arq_tasks.py`*: Preserves exact old CLI command strings, at the cost of awkward hyphenated directories and empty `domain/`/`application/`/`infrastructure/` skeletons inside `apps/worker/`. Since `docker-compose.yml`, `Makefile`, and `scripts/` are all in this same repo, flattening `apps/worker/<name>/` is cleaner and matches `dut-ai-data-platform`.

### Decision 7: Alembic Migrations at Repository Root

- **Decision**: Move `apps/api/alembic.ini` and `apps/api/alembic/` to root `alembic.ini` and `migrations/` (matching `dut-ai-data-platform`), updating `migrations/env.py` to import `core.config.db_settings`, `core.database.base.Base`, and all `modules.<domain>.infrastructure.models`.
- **Rationale**: Database schema belongs to the platform (`core` + `modules`), not to `apps/api`. Existing revision history (`alembic/versions/*`) is preserved intact so `alembic current` and `alembic upgrade head` remain 100% compatible with existing PostgreSQL databases.

### Decision 8: Automated Architectural Purity & Boundary Enforcement

- **Decision**: Add `tests/test_architecture_boundaries.py` using Python's `ast` module to statically verify on every test/CI run:
  1. `core/` never imports `modules` or `apps`.
  2. `modules/*/domain/` never imports `fastapi`, `sqlalchemy`, `sqlmodel`, `arq`, `apps`, or `modules/*/infrastructure`.
  3. `modules/` never imports `apps`.
  4. `apps/api/` never imports `apps.worker`.
  5. `apps/worker/<w>/` never imports `apps.api` or any other `apps.worker.<other>`.
- **Rationale**: Guarantees the architecture cannot regress back into API ↔ Worker coupling (directly satisfying SC-001 and SC-002).

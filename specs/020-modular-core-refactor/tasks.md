# Tasks: Modular Core & Delivery Separation

**Input**: Design documents from `/specs/020-modular-core-refactor/`  
**Prerequisites**: [plan.md](file:///Users/nguyenhuynh/Documents/projects/dut-ai-quiz/specs/020-modular-core-refactor/plan.md) (required), [spec.md](file:///Users/nguyenhuynh/Documents/projects/dut-ai-quiz/specs/020-modular-core-refactor/spec.md) (required), [research.md](file:///Users/nguyenhuynh/Documents/projects/dut-ai-quiz/specs/020-modular-core-refactor/research.md), [data-model.md](file:///Users/nguyenhuynh/Documents/projects/dut-ai-quiz/specs/020-modular-core-refactor/data-model.md), [architecture-boundaries.md](file:///Users/nguyenhuynh/Documents/projects/dut-ai-quiz/specs/020-modular-core-refactor/contracts/architecture-boundaries.md), [quickstart.md](file:///Users/nguyenhuynh/Documents/projects/dut-ai-quiz/specs/020-modular-core-refactor/quickstart.md)

**Tests**: Boundary verification tests (`tests/test_architecture_boundaries.py`), core/module unit tests, and migration of all existing backend test suites (`apps/api/test/*` and `apps/worker/worker-evaluate-homework/test/*`) are included to satisfy spec acceptance criteria and Constitution Principle IV.

**Organization**: Tasks are grouped by architectural setup, shared `core/` foundation, and user stories in priority order (`US1` → `US2` → `US3` → `US4`) so every milestone remains buildable and verifiable.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (`US1`, `US2`, `US3`, `US4`)
- Exact file paths are specified in every task description.

---

## Phase 1: Setup (Unified Packaging & Directory Scaffolding)

**Purpose**: Initialize top-level `core/`, `modules/`, `apps/worker/`, `migrations/`, and `tests/` layout plus unified root packaging without breaking existing code yet.

- [X] T001 Create top-level package directories and `__init__.py` markers in `core/__init__.py`, `modules/__init__.py`, `apps/__init__.py`, `apps/worker/__init__.py`, and `tests/__init__.py`
- [X] T002 Replace workspace-coupled root `pyproject.toml` with unified root package (`packages = ["core", "modules", "apps"]`) and per-runtime `[project.optional-dependencies]` (`api`, `worker-evaluate-homework`, `worker-hackathon`, `worker-lesson-index`, `worker-pdf-import`) plus `dev` dependency group in `pyproject.toml`, then regenerate `uv.lock` via `uv sync --all-extras --group dev`
- [X] T003 [P] Update Ruff target paths and Pyright/Pyrefly search paths to include `core`, `modules`, `apps`, and `tests` in `pyproject.toml`, `pyrightconfig.json`, and `pyrefly.toml`

---

## Phase 2: Foundational (Shared Core Infrastructure & Root Migrations)

**Purpose**: Build the domain-agnostic `core/` foundation with strictly scoped configuration modules (no monolithic compatibility `settings` shim) and relocate Alembic migrations to repository root.

**⚠️ CRITICAL**: No user story module migration can begin until `core/` and root `migrations/` are in place.

- [X] T004 Split `apps/api/app/config.py` into strictly scoped settings modules (reading root `.env`) in `core/config/app.py` (`app_settings`), `core/config/database.py` (`db_settings`), `core/config/redis.py` (`redis_settings`), `core/config/s3.py` (`s3_settings`), `core/config/auth.py` (`auth_settings`), `core/config/manage.py` (`manage_settings`), `core/config/ai.py` (`ai_settings`), `core/config/homework.py` (`homework_settings`), `core/config/sandbox.py` (`sandbox_settings`), `core/config/queues.py` (`queue_settings`), `core/config/pdf.py` (`pdf_settings`), and export only these scoped singletons in `core/config/__init__.py` (no `settings` compatibility alias)
- [X] T005 [P] Extract SQLAlchemy base, async engine/session factory (`pool_size=20`, `max_overflow=40`, `pool_timeout=30`), `DatabaseProvider`, and Unit of Work into `core/database/base.py`, `core/database/session.py`, `core/database/uow.py`, `core/database/unit_of_work.py`, and `core/database/__init__.py`
- [X] T006 [P] Extract pure Python domain exception hierarchy (`AppException`, `DomainValidationException`, `BadRequestException`, `NotFoundException`, `EntityNotFoundException`, `ForbiddenException`, `InsufficientResourceException`, `ResourceConflictException`, `ServiceUnavailableException`) into `core/exceptions/base.py` and `core/exceptions/__init__.py`
- [X] T007 [P] Extract shared utilities (`now_ict`, `VIETNAM_TZ`, string/slug helpers, YouTube URL parser) from `apps/api/app/core/` into `core/utils/datetime_utils.py`, `core/utils/string_utils.py`, `core/utils/youtube.py`, and `core/utils/__init__.py`
- [X] T008 [P] Extract security primitives (`create_access_token`, `decode_access_token` using `auth_settings`) and pure auth types (`UserContext`, `UserRole`, `SystemPermission`, `UserSource`, `normalize_role`, `resolve_permissions_for_roles`) into `core/security/jwt.py`, `core/security/auth_types.py`, and `core/security/__init__.py`
- [X] T009 [P] Extract S3/MinIO storage abstraction (`IS3Client`), implementation (`MinioClient` using `s3_settings`), and Dishka `StorageProvider` into `core/storage/interface.py`, `core/storage/minio_client.py`, `core/storage/di.py`, and `core/storage/__init__.py`
- [X] T010 [P] Extract Redis client factory (`redis_settings`) and Dishka `RedisProvider` into `core/cache/redis.py` and `core/cache/__init__.py`
- [X] T011 [P] Extract event bus contracts (`DomainEvent`, `EventBus`), `SimpleEventBus`, and `BusProvider` into `core/events/base.py`, `core/events/bus.py`, `core/events/simple_bus.py`, `core/events/di.py`, and `core/events/__init__.py`
- [X] T012 Relocate `apps/api/alembic.ini` and `apps/api/alembic/` to root `alembic.ini` and `migrations/` (preserving all revision files in `migrations/versions/`), and configure `migrations/env.py` to use `core.config.db_settings` and `core.database.base.Base`

**Checkpoint**: `core/` and root `migrations/` are ready — domain module extraction and worker decoupling can now proceed.

---

## Phase 3: User Story 1 - Independent Runtime Applications Depending Only on Shared Core and Domain Modules (Priority: P1) 🎯 MVP

**Goal**: Sever all direct dependencies between `apps/api` and all 4 background workers by extracting worker-shared business domains (`identity`, `learning`, `question_bank`, `pdf_import`, `homework`, `hackathon`) into `modules/` and making all 4 worker entrypoints thin ARQ adapters over `core/` and `modules/`.

**Independent Test**: Run AST boundary check `uv run pytest tests/test_architecture_boundaries.py -v` verifying zero imports between `apps/api` and `apps/worker/*`, and start/import each worker `WorkerSettings` independently without `apps/api`.

### Boundary Gate Test for User Story 1

- [X] T013 [US1] Create AST architectural boundary and purity test suite enforcing `core` isolation, `modules/*/domain` framework purity, zero `modules -> apps` imports, and zero cross-app imports (`apps/api` ↔ `apps/worker/*` and between sibling workers) in `tests/test_architecture_boundaries.py`

### Identity Module (Required by Homework Manage Notifier & API Auth)

- [X] T014 [P] [US1] Create `modules/identity/domain/` (`entities.py`, `interfaces.py`, `__init__.py`) migrating `UserEntity`, `AuthSessionEntity`, `ManageService` models, `IUserRepository`, `IAuthSessionRepository`, `ITokenService`, `IManageService`, `IDUTAIManageCache` from `apps/api/app/domain/`
- [X] T015 [P] [US1] Create `modules/identity/infrastructure/` (`models/user.py`, `models/auth_rbac.py`, `models/auth_session.py`, `repositories/users.py`, `repositories/auth_sessions.py`, `adapters/google_oauth.py`, `adapters/dut_ai_manage.py`, `adapters/dut_ai_manage_cache.py`, `adapters/profile_cache.py`, `adapters/token_service.py`) wired to `core.config` (`auth_settings`, `manage_settings`, `redis_settings`)
- [X] T016 [US1] Migrate `auth`, `me`, `user_service`, `auth_sessions`, `auth_roles` DTOs, services, and use cases into `modules/identity/application/` and create Dishka `IdentityProvider` in `modules/identity/di.py` (depends on T014, T015)

### Learning Module & Lesson Index Worker Decoupling

- [X] T017 [P] [US1] Create `modules/learning/domain/` (`entities.py`, `value_objects.py`, `interfaces.py`, `__init__.py`) migrating `Module`, `Lesson`, `LessonVideo`, `LessonEssayQuestion`, `LessonChunk`, `lesson_source_hash`, repository interfaces, `ILessonIndexQueue`, `IEmbeddingService`, and `IRerankService`
- [X] T018 [P] [US1] Create `modules/learning/infrastructure/` (`models/{module,lesson,lesson_video,lesson_essay_question,lesson_chunk}.py`, `repositories/*`, `adapters/{embedding_service,rerank_service,arq_lesson_index_queue}.py`) using `ai_settings` and `queue_settings`
- [X] T019 [US1] Migrate `modules/*` and `lessons/*` DTOs, use cases, `LessonChunker`, `LessonEmbeddingIndexer`, and `LessonIndexScheduler` into `modules/learning/application/` and create `LearningProvider` in `modules/learning/di.py` (depends on T017, T018)
- [X] T020 [US1] Replace `apps/worker/worker-lesson-index/` with thin ARQ entrypoint in `apps/worker/lesson_index/arq_tasks.py` importing exclusively from `core.*` and `modules.learning.*` (depends on T019)

### Question Bank & PDF Import Modules + PDF Worker Decoupling

- [X] T021 [P] [US1] Create `modules/question_bank/` (`domain/`, `application/{dtos,services,use_cases}`, `infrastructure/{models,repositories}`, `di.py`) migrating `Question`, `Tag`, `Difficulty`, `PoolType`, `QuestionOptionDTO`, `QuestionEmbeddingService`, and question/tag CRUD use cases
- [X] T022 [P] [US1] Create `modules/pdf_import/domain/` (`entities.py`, `interfaces.py`) and `modules/pdf_import/application/` (`dtos/pdf_import_dtos.py` with `ParsedQuestionPreview` replacing `app.presentation.schemas.pdf_import`, `services/`, and `use_cases/` including `ProcessPdfImportUseCase` moved from `worker-pdf-import`)
- [X] T023 [US1] Create `modules/pdf_import/infrastructure/` (`models/import_session.py`, `repositories/import_sessions.py`, `adapters/arq_pdf_import_queue.py`, `adapters/ai_pdf_parser.py` moved from `worker-pdf-import` using `pdf_settings`/`ai_settings`) plus API `PdfImportProvider` in `modules/pdf_import/di.py` and lazy worker factory in `modules/pdf_import/di_worker.py` (depends on T021, T022)
- [X] T024 [US1] Replace `apps/worker/worker-pdf-import/` with thin ARQ entrypoint in `apps/worker/pdf_import/arq_tasks.py` importing exclusively from `core.*`, `modules.pdf_import.*`, and `modules.question_bank.*` (depends on T023)

### Homework Module & Evaluate Homework Worker Decoupling

- [X] T025 [P] [US1] Create `modules/homework/domain/` (`entities.py`, `models.py`, `retry.py`, `fingerprints.py`, `errors.py`, `interfaces.py`) unifying API homework entities/interfaces and worker grading domain (`HomeworkRubric`, `SourceFile`, `GradingAttempt`, `GradingRetryPolicy`)
- [X] T026 [P] [US1] Create `modules/homework/infrastructure/` (`models/homework.py`, `repositories/{homeworks,postgres_grading_repository}.py`, `adapters/{arq_homework_queue,archive_reader,llm_clients,gemini_grading_engine,manage_webhook,manage_notifier}.py`) using `homework_settings`, `ai_settings`, `manage_settings`, `queue_settings`, and `core.storage.IS3Client`
- [X] T027 [US1] Migrate API homework use cases (`submit_homework_uc.py`, CRUD/list/detail) and worker grading use cases (`evaluate_submission.py`, `register_homework.py`, `retry_stale_homework.py`) into `modules/homework/application/`, and create `modules/homework/di.py` + `modules/homework/di_worker.py` (depends on T015, T018, T025, T026)
- [X] T028 [US1] Replace `apps/worker/worker-evaluate-homework/` with thin ARQ entrypoint and CLI script in `apps/worker/evaluate_homework/arq_tasks.py` and `apps/worker/evaluate_homework/scripts/retry_context_failures.py` importing exclusively from `core.*` and `modules.homework.*` (depends on T027)

### Hackathon Module & Hackathon Worker Decoupling

- [X] T029 [P] [US1] Create `modules/hackathon/domain/` (`entities.py`, `value_objects.py`, `services/hackathon_leaderboard.py`, `interfaces.py`) unifying API hackathon/submission entities & interfaces with worker sandbox/evaluator/cancellation/publisher interfaces
- [X] T030 [P] [US1] Create `modules/hackathon/infrastructure/` (`models/hackathon.py`, `repositories/*`, `adapters/{minio_submission_store,minio_artifact_store,redis_leaderboard_cache,redis_event_subscriber,redis_event_publisher,redis_cancellation,arq_submission_queue,csv_evaluator,docker_sandbox}.py`) using `sandbox_settings`, `queue_settings`, `redis_settings`, and `core.storage`
- [X] T031 [US1] Migrate all hackathon API use cases (CRUD, tasks, team registration, submissions, leaderboard) and `EvaluateHackathonSubmissionUseCase` into `modules/hackathon/application/`, and create `modules/hackathon/di.py` + `modules/hackathon/di_worker.py` (depends on T029, T030)
- [X] T032 [US1] Replace `apps/worker/worker-hackathon/` with thin ARQ entrypoint in `apps/worker/hackathon/arq_tasks.py` importing exclusively from `core.*` and `modules.hackathon.*` (depends on T031)

**Checkpoint**: All 4 workers (`evaluate_homework`, `hackathon`, `lesson_index`, `pdf_import`) are 100% decoupled from `apps/api` and import only `core.*` and `modules.*`.

---

## Phase 4: User Story 2 - Self-Contained Business Domain Modules & Thin API Shell (Priority: P1)

**Goal**: Migrate the remaining backend domains (`assessment`, `gamification`, `comment`, `media`) into self-contained `modules/`, slim `apps/api/` strictly to HTTP presentation (`routers/`, `schemas/`, `deps.py`, `abac.py`, `exceptions.py`, `di.py`, `main.py`), remove legacy `apps/api/app/` and old `apps/worker/worker-*/` trees, and verify isolated module tests.

**Independent Test**: Run per-module unit tests under `tests/modules/` without launching FastAPI or ARQ, and verify `apps/api` boots cleanly via `Dishka` container composing `core` + `modules`.

### Remaining Domain Modules

- [X] T033 [P] [US2] Create `modules/assessment/` (`domain/{entities,value_objects,events,exceptions,interfaces}.py`, `application/{handlers/attempt_handlers,services/scoring,use_cases/{exams,attempts}}`, `infrastructure/{models/{exam,attempt},repositories/{exams,exam_questions,attempts,focus_events}}`, `di.py`)
- [X] T034 [P] [US2] Create `modules/gamification/` (`domain/`, `application/{dtos,services/{game_hydration,game_items/*},use_cases/{game,leaderboard}}`, `infrastructure/{models/{game,game_answer},repositories/{game_sessions,game_answers},adapters/game_leaderboard_cache}`, `di.py`)
- [X] T035 [P] [US2] Create `modules/comment/` (`domain/`, `application/use_cases/*`, `infrastructure/{models/{comment,comment_reaction},repositories/{comments,comment_reactions}}`, `di.py`)
- [X] T036 [P] [US2] Create `modules/media/` (`application/use_cases/*`, `di.py`) consuming `core.storage.IS3Client` for file/image upload workflows

### Thin FastAPI Delivery Layer & Legacy Removal

- [X] T037 [US2] Move HTTP presentation layer from `apps/api/app/presentation/api/` to `apps/api/` (`apps/api/main.py`, `apps/api/di.py`, `apps/api/deps.py`, `apps/api/abac.py`, `apps/api/exceptions.py`, `apps/api/routers/*.py`, `apps/api/schemas/*.py`) and rewrite all imports to consume `core.*` and `modules.*` (depends on T016, T019, T021, T023, T027, T031, T033, T034, T035, T036)
- [X] T038 [US2] Update `migrations/env.py` to import all ORM model packages from `modules.{identity,learning,question_bank,pdf_import,assessment,homework,hackathon,gamification,comment}.infrastructure.models` instead of `app.infrastructure.persistence.models` (depends on T037)
- [X] T039 [US2] Delete legacy `apps/api/app/`, `apps/api/pyproject.toml`, `apps/api/README.md`, and legacy hyphenated `apps/worker/worker-*/` directories after verifying zero remaining references (depends on T020, T024, T028, T032, T037, T038)
- [X] T040 [P] [US2] Add isolated domain/use-case unit tests runnable without FastAPI or ARQ in `tests/modules/test_assessment_domain.py`, `tests/modules/test_homework_domain.py`, `tests/modules/test_hackathon_domain.py`, and `tests/modules/test_gamification_domain.py`

**Checkpoint**: All 10 domain modules are self-contained under `modules/`, `apps/api/` is a pure HTTP delivery layer, and legacy `apps/api/app/` is removed.

---

## Phase 5: User Story 3 - Centralized Cross-Cutting Shared Core & Zero Compatibility Shims (Priority: P2)

**Goal**: Verify every core utility, scoped configuration, database UoW, Redis cache, S3 storage, JWT security, and event bus is consumed consistently across `modules/` and `apps/` with zero monolithic `settings` compatibility shim.

**Independent Test**: Run `tests/core/` unit tests and grep across `core/`, `modules/`, `apps/`, `migrations/`, and `scripts/` confirming zero imports of `app.config` or `core.config.settings`.

- [X] T041 [US3] Audit all Python files in `core/`, `modules/`, `apps/`, `migrations/`, and `scripts/` to verify every config import uses explicit scoped settings (`app_settings`, `db_settings`, `redis_settings`, `s3_settings`, `auth_settings`, `manage_settings`, `ai_settings`, `homework_settings`, `sandbox_settings`, `pdf_settings`, `queue_settings`) and zero references to legacy `settings` or `app.*` remain
- [X] T042 [P] [US3] Add unit tests for scoped `core/config/` env loading, `core/security/jwt.py`, `core/database/unit_of_work.py`, and `core/events/simple_bus.py` in `tests/core/test_config_scoped.py`, `tests/core/test_security_jwt.py`, and `tests/core/test_events_bus.py`
- [X] T043 [US3] Update `tests/test_architecture_boundaries.py` to enforce the `no monolithic settings shim` rule (forbid `from core.config import settings` across `core`, `modules`, `apps`) and verify `core/` passes all purity checks

**Checkpoint**: Shared `core/` is verified end-to-end with zero legacy shims and strict scoped configuration imports.

---

## Phase 6: User Story 4 - Full Behavioral Parity, Containerization & Contract Verification (Priority: P2)

**Goal**: Migrate all existing API and worker test suites to `tests/`, update scripts, hooks, `Makefile`, `docker-compose.yml`, and all 5 Dockerfiles for slim extra-based builds, and verify 100% behavioral and OpenAPI contract parity.

**Independent Test**: Execute `make test`, `alembic check`, `make generate-api`, `make type-check`, `make lint`, and `docker compose build` with zero failures and zero OpenAPI contract regressions.

- [X] T044 [P] [US4] Migrate and update imports for all 44 API test files from `apps/api/test/` and `apps/api/test_api.py` into `tests/api/` (with shared fixtures in `tests/conftest.py`)
- [X] T045 [P] [US4] Migrate and update imports for all 4 worker test files from `apps/worker/worker-evaluate-homework/test/` into `tests/workers/evaluate_homework/`
- [X] T046 [P] [US4] Update standalone scripts `scripts/reindex_embeddings.py`, `apps/api/scripts/import_legacy_homeworks.py` (move to `scripts/import_legacy_homeworks.py`), `scripts/start-worker.cmd`, and `scripts/start-worker.ps1` to use `core.*`, `modules.*`, and `apps.worker.<name>.arq_tasks.WorkerSettings`
- [X] T047 [P] [US4] Rewrite multi-stage Dockerfiles (`apps/api/Dockerfile`, `apps/worker/evaluate_homework/Dockerfile`, `apps/worker/hackathon/Dockerfile`, `apps/worker/lesson_index/Dockerfile`, `apps/worker/pdf_import/Dockerfile`) to install only their target extra (`uv sync --extra <service> --frozen --no-dev --no-install-project`) and copy only `core/`, `modules/`, and their single target `apps/<service>/` (plus `migrations/` & `alembic.ini` for `api`)
- [X] T048 [US4] Update `docker-compose.yml`, `Makefile`, and `.githooks/pre-commit` to run `uvicorn apps.api.main:app`, `arq apps.worker.<name>.arq_tasks.WorkerSettings`, root `uv run alembic`, `uv run pytest tests/`, and `uv run ruff check/format core modules apps tests` (depends on T044, T045, T046, T047)
- [X] T049 [US4] Run full regression & contract verification: `uv run pytest tests/`, `uv run alembic check`, OpenAPI contract diff check against `apps/web/types/api.generated.d.ts`, `make type-check`, and `docker compose build` (depends on T048)

**Checkpoint**: Full test suite, Alembic migration check, frontend OpenAPI contract, and all 5 Docker container builds pass cleanly.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Final documentation alignment and end-to-end quickstart validation.

- [X] T050 [P] Update repository documentation (`README.md`, `apps/api/README.md` removal or update, `docs/` architecture notes if applicable) to reflect `core/`, `modules/`, `apps/`, `migrations/`, and `tests/`
- [X] T051 Run `uv run ruff check core modules apps tests` and `uv run ruff format --check core modules apps tests` and fix any remaining lint/format issues
- [X] T052 Execute all validation scenarios in `specs/020-modular-core-refactor/quickstart.md` end-to-end and verify clean `git status`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies — starts immediately.
- **Phase 2 (Foundational `core/` & root `migrations/`)**: Depends on Phase 1 — **BLOCKS all user story phases**.
- **Phase 3 (`US1` — Worker-Shared Modules & Zero Cross-App Dependencies)**: Depends on Phase 2. Delivers the primary architectural decoupling MVP.
- **Phase 4 (`US2` — Remaining Domain Modules & Thin API Shell)**: Depends on Phase 3 (because `apps/api/di.py` and legacy `apps/api/app/` removal require all 10 modules migrated).
- **Phase 5 (`US3` — Scoped Core Verification & Zero Shims)**: Depends on Phase 4 (full codebase audit after all modules/apps are migrated).
- **Phase 6 (`US4` — Tests Consolidation, Dockerfiles, Scripts & Contract Parity)**: Depends on Phase 4 & Phase 5.
- **Phase 7 (Polish)**: Depends on Phase 6.

### Parallel Opportunities

- **Phase 2**: T005–T011 (`database`, `exceptions`, `utils`, `security`, `storage`, `cache`, `events`) can execute in parallel once `core/config/` (T004) exists.
- **Phase 3 (`US1`)**: Each domain module's `domain/` and `infrastructure/` tasks (`identity`, `learning`, `question_bank`, `pdf_import`, `homework`, `hackathon`) can run in parallel (`T014/T015`, `T017/T018`, `T021`, `T022`, `T025/T026`, `T029/T030`), respecting only `homework` → `identity`/`learning` model references and `pdf_import` → `question_bank`.
- **Phase 4 (`US2`)**: `assessment` (T033), `gamification` (T034), `comment` (T035), and `media` (T036) can all be extracted in parallel.
- **Phase 6 (`US4`)**: Test migrations (T044, T045), script updates (T046), and Dockerfile rewrites (T047) can run in parallel.

### Parallel Example: User Story 1 Domain Extraction

```bash
# After Phase 2 Foundational completes, extract independent domain foundations in parallel:
Task: "Create modules/identity/domain/ (T014)"
Task: "Create modules/learning/domain/ (T017)"
Task: "Create modules/question_bank/ (T021)"
Task: "Create modules/hackathon/domain/ (T029)"
```

---

## Implementation Strategy

### MVP First (`Phase 1` + `Phase 2` + `Phase 3 / US1`)

1. Complete Phase 1 (Setup) + Phase 2 (Foundational `core/` + root `migrations/`).
2. Complete Phase 3 (`US1`): Extract the 6 worker-shared domains (`identity`, `learning`, `question_bank`, `pdf_import`, `homework`, `hackathon`) and decouple all 4 workers completely from `apps/api`.
3. **STOP & VALIDATE**: Run `tests/test_architecture_boundaries.py` confirming zero `apps/worker/* -> apps/api` imports and smoke-test all 4 workers independently.

### Incremental Completion (`US2` → `US3` → `US4`)

1. Complete Phase 4 (`US2`): Migrate `assessment`, `gamification`, `comment`, `media`, slim `apps/api/`, delete legacy `apps/api/app/`.
2. Complete Phase 5 (`US3`): Verify scoped `core/config` usage everywhere with zero monolithic `settings` shim and run `tests/core/`.
3. Complete Phase 6 (`US4`) & Phase 7 (Polish): Migrate all 48 existing test files to `tests/`, update Dockerfiles/Makefile/hooks, and verify full behavioral, OpenAPI contract, and container build parity.

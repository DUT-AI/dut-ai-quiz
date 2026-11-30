<!--
# Sync Impact Report
- Version change: 2.1.0 -> 2.2.0
- List of modified principles:
  - II. Single Source of Truth API Contracts (Contract-Driven): Clarified that `apps/api/schemas/` MUST NOT keep DTO alias/re-export shims (`X = XDTO`); routers and tests MUST import `*DTO` directly from `modules/<domain>/application/dtos`.
  - IV. Test-Driven Verification & Quality Gates (NON-NEGOTIABLE): Added mandatory `uv run pyright core modules apps` static type checking gate (zero errors) alongside Ruff, Pytest, and frontend checks.
- Added sections: None (updated Tooling Standards and Pre-Commit Verification to include `pyright`).
- Removed sections: None
- Follow-up TODOs: None
-->

# DUT-AI Quiz Constitution

## Core Principles

### I. 3-Layer Modular Monolith & Lightweight DDD
Backend architecture MUST strictly separate shared infrastructure, business domains, and delivery entrypoints across three isolated top-level packages (`core/`, `modules/`, `apps/`):
- **`core/` (Domain-Agnostic Shared Infrastructure)**: Houses cross-cutting technical primitives (`config/`, `database/`, `security/`, `storage/`, `cache/`, `events/`, `exceptions/`, `http/`, `ai/`, `utils/`). `core/` MUST NEVER import from `modules/` or `apps/`.
- **Strict Scoped Configuration (No Compatibility Shims)**: `core/config/` MUST expose domain-scoped settings singletons (`app_settings`, `db_settings`, `redis_settings`, `s3_settings`, `auth_settings`, `manage_settings`, `ai_settings`, `homework_settings`, `sandbox_settings`, `queue_settings`, `pdf_settings`). Re-introducing a monolithic `settings` shim or importing `app.config` is strictly prohibited.
- **`modules/<domain>/` (Self-Contained Business Domains)**: All domain logic lives in cohesive modules (`identity`, `learning`, `question_bank`, `pdf_import`, `homework`, `hackathon`, `assessment`, `gamification`, `comment`, `media`), each structured as:
  - `domain/`: Entities, value objects, domain services, domain events, domain exceptions, and repository/adapter interfaces (`Protocol`/`ABC`). `domain/` MUST stay framework-pure (MUST NOT import `fastapi`, `starlette`, `sqlalchemy`, `arq`, `uvicorn`, `dishka`, `boto3`, `botocore`, `redis`, `google.genai`, `docker`, or its own `infrastructure/`).
  - `application/`: Use case interactors (`execute(...)`), pure application services, event handlers, and canonical DTOs (`application/dtos/`). Use cases MUST NOT accept `user_role` for role-based RBAC; `user_id` is passed only when required for resource ownership checks or audit logging.
  - **Boundary Normalization (No Scattered `getattr`)**: Type coercion and legacy payload normalization (e.g., `QuestionOptionEntity.from_dict`) MUST happen once at the domain/infrastructure deserialization boundary. Application services and use cases MUST rely on typed entity attributes directly rather than defensive `getattr(...)` chains.
  - `infrastructure/`: SQLAlchemy ORM models, repository implementations, queue/cache/storage/LLM/sandbox adapters.
  - `di.py` (and `di_worker.py` where workers pull heavy dependencies): Dishka `Provider` classes for API composition and lazy worker factories so `apps/api` never loads worker-only libraries (`docker`, `py7zr`, `rarfile`, `paddleocr`, etc.).
  - `modules/` MUST NEVER import `apps/`, `fastapi`, or legacy `worker_*` packages; `arq` imports inside `modules/` are permitted only inside `infrastructure/`. Cross-module coupling MUST remain acyclic, using domain protocols or `sqlalchemy.table(...)` rather than cross-domain ORM model coupling.
- **`apps/` (Thin Delivery Layer)**:
  - `apps/api`: Thin FastAPI HTTP shell (`main.py`, `di.py`, `deps.py`, `abac.py`, `exceptions.py`, `routers/`, `schemas/`). Role-based authorization MUST be enforced at the API layer via `deps.py` dependencies (`TeacherUser`, `AdminUser`, `RequirePermissions`). Every route MUST declare explicit `response_model` types; raw SQL or direct database queries in routers are prohibited.
  - `apps/worker/<name>`: Thin ARQ worker entrypoints (`evaluate_homework`, `hackathon`, `lesson_index`, `pdf_import` exporting `arq_tasks.WorkerSettings`).
  - Delivery apps depend ONLY on `core/` and `modules/`, with ZERO cross-dependencies between `apps/api` and `apps/worker/*` or between sibling workers.
- *Rationale*: Keeps domain rules testable without FastAPI or ARQ, enables slim independent container builds per runtime, and guarantees acyclic dependencies verified mechanically by AST checks.

### II. Single Source of Truth API Contracts (Contract-Driven)
All client-server interactions MUST adhere to strict, typed schemas:
- **Canonical Application DTOs & Thin API Schemas**: Shared DTOs MUST be defined once in `modules/<domain>/application/dtos/` (or `dtos.py`) and imported directly by `apps/api/routers/` and tests. `apps/api/schemas/` MUST ONLY hold API-specific wrappers/envelopes (e.g., `HomeworkListResponse`) or delivery-only schemas; keeping duplicate definitions or DTO alias/re-export shims (`X = XDTO`) in `apps/api/schemas/` is strictly prohibited.
- Every FastAPI endpoint MUST define explicit Pydantic `response_model` and input body types. Raw untyped dictionaries or loose JSON payloads are strictly prohibited.
- The frontend (`apps/web`) MUST generate and synchronize types directly from FastAPI's OpenAPI specification using `openapi-typescript` (`make generate-api` / `npm run generate:api`).
- Schema definitions in `apps/web/types/api.generated.d.ts` serve as the canonical contract. Frontend features MUST consume them via the centralized `Schema<"ModelName">` utility (as established in `features/game/types.ts` and `features/attempts/types.ts`).
- **Ban on Duplicate Zod Boilerplate**: Frontend internal API queries MUST NOT re-declare redundant manual Zod schemas for responses; React Query hooks consume `apiGet<T>` and `apiPost<T>` with OpenAPI `Schema<"ModelName">` types. Runtime Zod validation is reserved strictly for untrusted user form inputs and external webhook boundaries.
- **Ban on Defensive Type Dilution**: Strict data types MUST be preserved across the contract boundary. Boolean fields MUST remain strictly `boolean | null`; defensive unions such as `z.union([z.boolean(), z.string(), z.number()])` are strictly forbidden.
- **Canonical Entity Identifiers**: An entity's primary identifier MUST be named `id` consistently across all models and endpoints. Dual aliasing (`id` and `question_id` on the same object) is prohibited.
- *Rationale*: Eliminates drift between backend reality and frontend expectations, prevents runtime crashes, guarantees true type safety, and eliminates redundant maintenance overhead.

### III. Feature-First Frontend Architecture
The frontend codebase MUST be organized by business domain features:
- Code resides in `apps/web/features/<feature>/` (`components/`, `hooks/`, `queries.ts`, `types.ts`).
- DTO contracts from the API are mapped directly into clean frontend domain models using `Schema<"Model">`.
- TypeScript compile-time checking is the primary safety mechanism for internal API data.
- UI components MUST be decomposed into cohesive subcomponents and focused custom hooks (< 150-250 lines per component), avoiding monolithic god-components.
- *Rationale*: Prevents spaghetti dependencies, eliminates cross-feature import tangles, and maximizes maintainability and component reusability.

### IV. Test-Driven Verification & Quality Gates (NON-NEGOTIABLE)
Every change to application logic, architectural boundaries, or API contracts MUST be verified:
- **Architectural Boundary Gate**: AST boundary checks (`uv run pytest tests/test_architecture_boundaries.py`) MUST pass with zero violations (`core` isolation, `modules/*/domain` purity, zero `modules -> apps`, zero cross-app dependencies, and no monolithic `settings` shim).
- **Backend Static Type Gate**: `uv run pyright core modules apps` (`typeCheckingMode = "basic"`) MUST pass with zero errors to catch attribute, method-override, and router-to-DTO signature mismatches before runtime.
- **Backend Suites**: Unified Pytest suites (`uv run pytest tests/`) MUST cover `tests/core/`, isolated `tests/modules/`, API routes (`tests/api/`), and worker logic (`tests/workers/`).
- **Frontend**: TypeScript type checking (`make type-check`) and linting (`npm run lint`) MUST pass with zero errors.
- **Pre-commit Gate**: Automated checks (`make check` / `.githooks/pre-commit`) MUST verify Ruff linting/formatting across `core modules apps tests`, ESLint/TypeScript integrity, and tests before any commit is accepted.
- *Rationale*: Guarantees architectural decay and functional regressions are caught automatically at the developer workstation before reaching staging or production.

### V. Authority, Timing & In-Memory Computation Separation
State, timing authority, and persistence MUST have a single, unambiguous owner:
- Client holds UI interaction state (finite state machines for turns, navigation palettes, countdown displays).
- Server holds persistence, authorization, scoring calculation, expiration enforcement, and anti-cheat validation authority.
- **Timing & Grace Periods**: Server strictly governs exam expirations with standard tolerance windows (10-second patch cutoff to reject late answer tampering, 60-second submit grace window to absorb client network latency at deadline).
- **In-Memory Computation over Unneeded Migrations**: Derived metrics that can be calculated from immutable event records or snapshots (such as `correct_count`, `total_questions`, or review state) SHOULD be calculated in-memory during scoring or presentation rather than mutating database table schemas without justification.
- Idempotency MUST be enforced for critical actions (submitting answers, finalizing attempts, claiming rewards).
- *Rationale*: Eliminates race conditions, clock drift vulnerabilities, and unneeded database migration overhead.

## Technology Standards & Monorepo Tooling

The project MUST strictly adhere to the standardized tooling stack:
- **Monorepo Packaging**: Unified root `pyproject.toml` and `uv.lock` (`uv sync --all-extras --group dev` locally) with per-runtime optional extras (`api`, `worker-evaluate-homework`, `worker-hackathon`, `worker-lesson-index`, `worker-pdf-import`) so Docker containers install only their required dependencies and copy only `core/`, `modules/`, and their target `apps/<service>/`.
- **Backend Stack**: Python `3.12` (`>=3.11, <3.13`), `uv`, FastAPI, Dishka (dependency injection), SQLAlchemy 2.0 (async) + `pgvector`, PostgreSQL, Redis + ARQ workers, and root Alembic (`alembic.ini` + `migrations/`) importing all ORM models from `modules.*.infrastructure.models`.
- **Frontend Stack**: Next.js 14 (App Router), React 18, TypeScript 5, Tailwind CSS, TanStack Query v5 for server state.
- **Tooling Standards**: `ruff` for Python formatting and linting across `core`, `modules`, `apps`, `tests`, `migrations`, `scripts`; `pyright` (`typeCheckingMode = "basic"`) for backend static type checking across `core`, `modules`, `apps`; ESLint & TypeScript (`tsc --noEmit`) for `apps/web`.

## Development Workflow & Quality Gates

Development MUST follow a disciplined lifecycle:
1. **API Changes**: When modifying backend endpoints or schemas, ensure explicit `response_model` is defined in `apps/api/routers/` & `apps/api/schemas/`, then run `make generate-api` to synchronize frontend contract types.
2. **Database Changes**: Place ORM models in `modules/<domain>/infrastructure/models/` registered in `migrations/env.py`, then generate revisions from repo root via `make alembic-revision MSG="description"` and apply via `make migrate`.
3. **Pre-Commit Verification**: Run the full verification suite before committing:
   - Python linting, formatting & static type checking (`uv run ruff check core modules apps tests`, `uv run ruff format --check core modules apps tests`, and `uv run pyright core modules apps`).
   - Architecture & regression tests (`uv run pytest tests/`).
   - Frontend linting & type verification (`make lint` and `make type-check`).
4. **Code Reviews**: Code changes MUST pass all AST architectural boundary tests and satisfy all core principles without introducing untested legacy backward-compatibility shims.

## Governance

This Constitution is the supreme development policy for the `dut-ai-quiz` project:
- **Precedence**: The principles defined in this constitution supersede informal practices, personal preferences, or ad-hoc conventions.
- **Amendments**: Amendments require formal documentation, explicit justification, a semantic version increment, and team consensus.
- **Versioning Policy**: Semantic versioning MUST be applied:
  - **MAJOR** (e.g., 2.0.0): Incompatible principle removal or core architectural shift.
  - **MINOR** (e.g., 2.1.0): New principles, expanded guidance, or added technology standards.
  - **PATCH** (e.g., 2.0.1): Clarifications, wording corrections, or minor adjustments.
- **Compliance**: All pull requests, architecture decisions, and code reviews MUST verify compliance with this Constitution.

**Version**: 2.2.0 | **Ratified**: 2026-10-25 | **Last Amended**: 2026-12-01

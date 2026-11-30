# Feature Specification: Modular Core & Delivery Separation

**Feature Branch**: `020-modular-core-refactor`

**Created**: 2026-12-01

**Status**: Draft

**Input**: User description: "Tôi muốn refactor lại source code dut-ai-quiz như repo dut-ai-data-platform, tách các core domain vào 1 folder module để api, worker chỉ là các cách triển khai. không muốn cái api, worker phải phụ thuộc lẫn nhau mà cả 2 đều phụ thuộc vào module và core"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Independent Runtime Applications Depending Only on Shared Core and Domain Modules (Priority: P1)

System maintainers and operators want the HTTP API service and all background worker services to act strictly as thin delivery entrypoints rather than owning business logic or depending on each other. When a change is made to a delivery mechanism (such as adding a new HTTP endpoint or a new background job consumer), it consumes the appropriate domain module and shared core capabilities without importing or coupling to any other delivery application.

**Why this priority**: Decoupling the API service and background workers is the primary architectural goal. Eliminating cross-application dependencies prevents circular coupling, allows independent deployment and scaling of each runtime, and establishes the foundational boundary between business logic and delivery channels.

**Independent Test**: Inspect the dependency graph across all delivery applications (API service and all background workers) and verify that zero delivery applications reference or depend on any other delivery application, while all delivery applications resolve their capabilities exclusively from the shared core and domain modules.

**Acceptance Scenarios**:

1. **Given** the refactored codebase, **When** an automated boundary check inspects all imports and dependencies of the API application, **Then** the API application depends only on shared core capabilities and domain modules, with zero dependencies on any worker application.
2. **Given** the refactored codebase, **When** an automated boundary check inspects all imports and dependencies of every background worker application, **Then** each worker depends only on shared core capabilities and domain modules, with zero dependencies on the API application or any other worker application.
3. **Given** a domain capability shared by both the API and a background worker (such as homework evaluation, hackathon judging, lesson indexing, or PDF import), **When** either runtime executes that capability, **Then** both runtimes invoke the exact same domain module logic rather than duplicating business rules.

---

### User Story 2 - Self-Contained Business Domain Modules (Priority: P1)

Developers working on a specific product capability (such as assessments, homework, lessons, gamification, identity, or hackathons) want all domain entities, business rules, use cases, and data access abstractions for that capability organized inside a dedicated domain module folder. Developers can locate, understand, and test an entire business domain in one place without navigating scattered application layers across separate services.

**Why this priority**: Consolidating each business domain into a cohesive module eliminates duplicated logic between the API and workers, clarifies ownership, and enables domain logic to be tested independently of HTTP servers or message queue consumers.

**Independent Test**: Select any migrated domain module and run its unit and integration test suite in isolation without starting an HTTP server or background worker process; verify all domain rules and use cases pass.

**Acceptance Scenarios**:

1. **Given** a business domain (e.g., homework, exams/attempts, lessons, hackathon, gamification, identity), **When** a developer inspects the `modules` directory, **Then** all domain models, business services, use cases, and persistence/integration abstractions for that domain are encapsulated within its own module boundary.
2. **Given** a domain module, **When** its automated test suite is executed without launching the API server or any worker runtime, **Then** all domain use cases and business rules can be verified independently.
3. **Given** two separate domain modules, **When** one module needs to interact with another, **Then** it communicates through explicit, well-defined module boundaries or shared core contracts rather than reaching into another module's internal persistence or private implementation.

---

### User Story 3 - Centralized Cross-Cutting Shared Core (Priority: P2)

Platform engineers want cross-cutting technical foundations—such as configuration management, database session and transaction handling, security/authentication primitives, object storage, event/messaging abstractions, and common utilities—centralized in a dedicated `core` folder. Neither domain modules nor delivery applications need to re-implement or duplicate infrastructure plumbing.

**Why this priority**: A single shared core ensures consistent configuration, error handling, security enforcement, and transaction management across the API and all background workers, preventing drift and boilerplate duplication.

**Independent Test**: Verify that all delivery applications and domain modules obtain configuration, persistence sessions, storage access, and common utilities from the centralized `core` layer, with no duplicate copies of these primitives inside individual applications.

**Acceptance Scenarios**:

1. **Given** the refactored repository, **When** any delivery application or domain module initializes database access, configuration, security helpers, or object storage, **Then** it uses the centralized `core` primitives.
2. **Given** an update to a cross-cutting behavior (such as error formatting, authentication token validation, or transaction lifecycle), **When** the change is applied in `core`, **Then** both the API service and all background workers automatically inherit the consistent behavior.

---

### User Story 4 - Full Behavioral Parity Across Existing End-User & Worker Workflows (Priority: P2)

End users (students, instructors, administrators) and external integrated systems (such as the web client and external management webhooks) expect every existing feature—authentication, lessons, exams, attempts, homework submission and grading, hackathons, gamification, and PDF imports—to continue functioning identically after the structural refactoring.

**Why this priority**: Structural refactoring must not introduce regressions, break client contracts, or alter external system integrations.

**Independent Test**: Execute the full existing backend test suite, contract verification against the web frontend, and end-to-end worker workflows to confirm 100% functional parity with pre-refactor behavior.

**Acceptance Scenarios**:

1. **Given** the existing web client and external webhook consumers, **When** they interact with the refactored API service and background workers, **Then** all request/response contracts, status codes, webhook payloads, and grading outcomes match pre-refactor behavior with zero breaking changes.
2. **Given** existing persisted data in the database and object storage, **When** the refactored API and workers start up, **Then** they read and write existing data seamlessly without requiring destructive data migration.

---

### Edge Cases

- What happens when a background worker needs to notify an external system or trigger a side effect previously handled inside the API codebase (e.g., post-grading webhooks or status updates)? The shared notification/integration capability MUST reside in the appropriate domain module or `core`, so the worker invokes it directly without importing the API application.
- How are shared domain data models handled when both the API and a worker read/write the same underlying records? Both runtimes reference the single canonical model and repository definitions inside the owning domain module, preventing schema or validation drift.
- What happens if a new delivery channel (such as a CLI tool, scheduled job, or a new worker) is introduced in the future? It MUST be addable as a new thin entrypoint under the applications layer that composes existing `core` and `modules` without modifying domain business rules.
- How is partial/incremental migration handled while refactoring multiple domains? Each domain migration MUST keep the system buildable, lint-clean, and passing all existing tests at every milestone rather than leaving the repository in a broken state.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The codebase MUST be organized into three distinct architectural layers with strict one-way dependency flow: a centralized shared `core` layer, a `modules` layer containing self-contained business domains, and an `apps` layer containing thin runtime/delivery entrypoints (HTTP API service and background workers).
- **FR-002**: Delivery applications in `apps` (the API service and every background worker) MUST NOT depend on or import from one another; all cross-runtime shared logic MUST reside in `modules` or `core`.
- **FR-003**: Domain modules in `modules` MUST encapsulate their own domain entities, business rules, use cases, data transfer contracts, and persistence/external-service abstractions.
- **FR-004**: Cross-cutting technical capabilities (configuration, database session/transaction management, security primitives, storage abstractions, event/messaging primitives, exception handling, and shared utilities) MUST be consolidated in `core`.
- **FR-005**: Delivery applications in `apps` MUST be limited to transport/runtime concerns: routing, request/message parsing, dependency wiring, lifecycle startup/shutdown, and delegating execution to domain module use cases.
- **FR-006**: Every existing business capability currently split or duplicated between the API and workers (including homework evaluation and notifications, hackathon processing, lesson indexing, and PDF importing) MUST be unified into its respective domain module so both API and workers execute the single source of truth.
- **FR-007**: All external HTTP API contracts consumed by the web frontend, message queue payload contracts between API and workers, and external webhook contracts MUST remain backward-compatible with zero breaking changes.
- **FR-008**: Existing database schemas and persisted records MUST remain fully compatible throughout and after the refactoring without requiring data loss or destructive migrations.
- **FR-009**: The project build, packaging, containerization, and quality verification workflows (linting, type checking, and automated tests) MUST support the unified `core`, `modules`, and `apps` structure.

### Key Entities

- **Shared Core (`core`)**: The foundational layer providing cross-cutting infrastructure and primitives (configuration, persistence lifecycle, security, storage, messaging, error handling, utilities) with zero knowledge of specific business domains or delivery transports.
- **Domain Module (`modules/<domain>`)**: An independent, cohesive unit representing a single business capability (e.g., identity, lessons, exams/attempts, questions, homework, hackathon, gamification, comments, uploads/import) that owns its domain logic, use cases, and data boundaries.
- **Delivery Application (`apps/<runtime>`)**: A runnable deployment unit (the HTTP API server or a specific background worker) responsible solely for receiving external triggers (HTTP requests, queue messages, scheduled tasks), wiring dependencies, and invoking domain module use cases.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Zero cross-dependencies exist between any two delivery applications (API service and all 4 background workers), verified by automated dependency/import boundary checks passing with 0 violations.
- **SC-002**: 100% of business domain logic previously duplicated or split across the API and background workers is consolidated into `modules/`, with zero business use cases remaining inside `apps/` delivery entrypoints.
- **SC-003**: 100% of existing automated backend tests pass after the refactoring, and domain module tests can execute without starting an HTTP server or worker runtime.
- **SC-004**: 100% of external API contracts (verified against frontend contract generation and type-checking) remain unchanged with zero breaking changes for the web application.
- **SC-005**: All runtime services (API service and all background workers) build, start, and pass health/smoke checks cleanly using the unified `core` and `modules` layout.

## Assumptions

- The web frontend (`apps/web`) is out of scope for structural refactoring, except for verifying that its generated API contract remains unchanged.
- All backend runtime applications (the API service and all 4 background workers: homework evaluation, hackathon, lesson indexing, and PDF import) are included in the target architecture scope.
- The refactoring will preserve existing external behavior, database schemas, and message formats so that deployments and existing data remain unaffected.
- Domain boundaries will align with the existing business domains in the platform rather than introducing speculative new product features during the refactor.

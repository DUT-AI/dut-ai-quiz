# Feature Specification: Service Dependency Isolation

**Feature Branch**: `019-split-container-dependencies`

**Created**: 2026-11-30

**Status**: Draft

**Input**: User description: "Hiện tại tôi thấy có 1 vấn đề là có container đã sử dụng chung 1 môi trường có các thư viện dư thừa, ví dụ evaluate homework thì ko cần những thư viện ocr, ..., hãy lên plan để tách thư viện ra giúp tôi"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Independent Service Runtime Environments (Priority: P1)

As a system operator deploying and maintaining the platform, I want each backend service and background worker container to include only the runtime capabilities required for its own responsibilities, so that containers do not carry unused libraries from unrelated features (for example, the homework evaluation service does not bundle document optical character recognition or web-serving components).

**Why this priority**: Eliminating redundant dependencies across containers directly reduces image size, disk consumption, build duration, and deployment failures caused by running out of storage during builds.

**Independent Test**: Can be fully tested by building each service container independently and verifying that each container starts cleanly, executes its assigned workload, and contains no capabilities belonging exclusively to other services.

**Acceptance Scenarios**:

1. **Given** the platform has multiple backend services (API server, homework evaluation, document import, code execution judging, and content indexing), **When** each service image is built, **Then** each image includes only shared core components and its own service-specific capabilities.
2. **Given** the homework evaluation service is built and started, **When** its runtime environment is inspected, **Then** it contains no document optical character recognition, web request serving, or unrelated media processing components.
3. **Given** the document import service is built and started, **When** its runtime environment is inspected, **Then** it contains document processing and optical character recognition capabilities without pulling in unrelated code execution or homework archive handling components.

---

### User Story 2 - Preserved Shared Domain Logic Without Duplication (Priority: P2)

As a developer maintaining the platform, I want shared business rules, data models, configuration, and storage access to remain in a single shared layer used by all services, so that separating service environments does not force code duplication or cause behavior drift between services.

**Why this priority**: Splitting environments naively by copying shared models or configuration into each service would create maintenance overhead and inconsistent behavior.

**Independent Test**: Can be tested by updating a shared domain rule or data model in one place and verifying that both the API service and all background worker services reflect the change without duplicating definitions.

**Acceptance Scenarios**:

1. **Given** a shared data entity or configuration setting is needed by multiple services, **When** a developer updates it in the shared layer, **Then** every dependent service receives the updated definition automatically on its next build.
2. **Given** a shared component is only needed by the API server (such as web routing or authentication token handling), **When** a background worker builds against the shared layer, **Then** the worker does not inherit the API-only dependencies.

---

### User Story 3 - Faster, Storage-Efficient Builds & Zero Functional Regression (Priority: P3)

As a platform operator deploying updates on resource-constrained servers, I want building and restarting individual services to be fast, cache-friendly, and free of regressions across all existing workflows, so that routine deployments succeed reliably without exhausting disk space.

**Why this priority**: Ensures the separation delivers tangible operational improvements while keeping every user-facing feature working identically.

**Independent Test**: Can be tested by running the full automated test suite for each service and exercising end-to-end workflows (homework grading, document import, code evaluation, content indexing, and web API requests) after rebuilding all containers.

**Acceptance Scenarios**:

1. **Given** a code change affects only one worker service, **When** that service is rebuilt, **Then** unrelated services are unaffected and the build completes without pulling unrelated heavy dependencies.
2. **Given** all services are rebuilt with isolated environments, **When** existing automated tests and core user workflows run, **Then** 100% of existing functionality passes with no missing capability errors at runtime.

---

### Edge Cases

- What happens when a worker service invokes a shared helper that previously assumed web-only or API-only capabilities were always present? The shared core MUST NOT import service-specific capabilities at module load time.
- How does the system behave when a shared capability (such as document parsing or AI client integration) is used by both the API service and a specific worker, but not by other workers? That capability MUST be isolated so only the services that actually use it include it.
- What happens during local development when all services are tested together in a single workspace? Developers MUST still be able to run tests and checks across all services without breaking local workflows.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST separate runtime dependencies per service role so that each deployable container installs only shared core dependencies plus the dependencies required by that service's domain responsibilities.
- **FR-002**: The system MUST isolate heavy or specialized capabilities (such as optical character recognition, document parsing, container-based code execution, archive extraction, and web API serving) so they are present only in the service containers that perform those functions.
- **FR-003**: The system MUST maintain a single shared core for common data models, configuration, database access, queue messaging, and object storage access without duplicating business logic across services.
- **FR-004**: Each service MUST be able to build, start, and execute its background jobs or request handling independently without requiring unused capabilities from sibling services.
- **FR-005**: The separation MUST preserve all existing API endpoints, background job behaviors, and local development workflows with zero functional regressions.
- **FR-006**: The build configuration for each service MUST clearly declare its required capabilities so operators and developers can audit what each container includes.

### Key Entities

- **Service Container**: An independently built and deployed runtime unit (API server, homework evaluation worker, document import worker, code execution worker, or content indexing worker) with a clearly bounded set of responsibilities.
- **Shared Core**: The common foundation providing data definitions, persistence, configuration, messaging, and storage access without coupling to service-specific runtime tools.
- **Capability Group**: A cohesive set of external capabilities (such as web serving, optical character recognition, archive handling, or container orchestration) assigned only to the services that require it.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Every non-OCR worker container (homework evaluation, code execution, content indexing) contains zero OCR or document-layout processing dependencies, and no background worker container includes web-server-only components.
- **SC-002**: Total combined disk size across all backend and worker container images is reduced by at least 25% compared to the pre-split baseline.
- **SC-003**: Rebuilding non-OCR worker containers completes at least 30% faster on a clean build than the pre-split baseline due to smaller dependency sets.
- **SC-004**: 100% of existing automated test suites across all services pass after dependency separation, and every service starts and processes a sample job or request successfully.

## Assumptions

- Existing services continue to run as separate containers orchestrated together in deployment.
- Local development continues to support running tests across all services from the same repository.
- No changes to external API contracts, database schemas, or user-facing features are required as part of this dependency separation.

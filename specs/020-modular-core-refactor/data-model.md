# Architectural Module & Domain Ownership Map (`data-model.md`)

**Feature**: `020-modular-core-refactor` | **Date**: 2026-12-01

> Note: This refactoring introduces **zero database schema changes**. All PostgreSQL tables, columns, indexes, and constraints remain 100% identical. This document defines the **architectural ownership model** across `core/`, `modules/`, and `apps/`.

---

## 1. Layer Dependency Model

```text
          ┌─────────────────────────┐
          │   apps/api  (FastAPI)   │   apps/worker/* (4 ARQ Workers)
          │   apps/web  (Next.js)   │   scripts/      (CLI utilities)
          └────────────┬────────────┘              │
                       │                           │
                       ▼                           ▼
          ┌────────────────────────────────────────────────────────┐
          │                    modules/<domain>                    │
          │  application/ (use_cases, dtos, services, handlers)    │
          │  domain/      (entities, value_objects, interfaces)    │
          │  infrastructure/ (models, repositories, adapters)      │
          └────────────────────────────┬───────────────────────────┘
                                       │
                                       ▼
          ┌────────────────────────────────────────────────────────┐
          │                         core/                          │
          │  config/ · database/ · security/ · storage/ · cache/   │
          │  events/ · exceptions/ · utils/                        │
          └────────────────────────────────────────────────────────┘
```

**Invariants**:
- `apps/*` MUST NEVER import from sibling `apps/*`.
- `modules/*` MUST NEVER import from `apps/*`.
- `modules/*/domain/*` MUST NEVER import from infrastructure frameworks (`sqlalchemy`, `fastapi`, `arq`, `boto3`, `redis`, `httpx`).
- `core/*` MUST NEVER import from `modules/*` or `apps/*`.

---

## 2. Shared Core (`core/`) Ownership

| Subpackage | Current Source (`apps/api/app/...`) | Owned Abstractions & Primitives |
|---|---|---|
| `core/config/` | `app/config.py` | Scoped Pydantic settings (`app_settings`, `db_settings`, `redis_settings`, `s3_settings`, `auth_settings`, `manage_settings`, `ai_settings`, `homework_settings`, `sandbox_settings`, `pdf_settings`, `queue_settings`) — zero monolithic `settings` compatibility shim |
| `core/database/` | `app/infrastructure/database.py`, `app/infrastructure/di/database.py`, `app/infrastructure/persistence/models/base.py` | `Base`, `engine`, `AsyncSessionLocal`, `get_session`, `DatabaseProvider`, `IUnitOfWork`, `SqlAlchemyUnitOfWork` |
| `core/security/` | `app/core/jwt.py`, `app/domain/entities/auth_enums.py` | `create_access_token`, `decode_access_token`, `UserContext`, `UserRole`, `SystemPermission`, `UserSource`, `normalize_role`, `resolve_permissions_for_roles` |
| `core/storage/` | `app/domain/interfaces/s3_client.py`, `app/infrastructure/clients/minio_client.py` | `IS3Client`, `MinioClient`, `StorageProvider` |
| `core/cache/` | `app/infrastructure/cache/redis_client.py`, `app/infrastructure/di/cache.py` (Redis base) | Redis client factory, `RedisProvider` |
| `core/events/` | `app/domain/events/{base.py, bus.py}`, `app/infrastructure/bus/simple_bus.py`, `app/infrastructure/di/bus.py` | `DomainEvent`, `EventBus`, `SimpleEventBus`, `BusProvider` |
| `core/exceptions/` | `app/domain/exceptions/exceptions.py` | `AppException`, `DomainValidationException`, `BadRequestException`, `NotFoundException`, `EntityNotFoundException`, `ForbiddenException`, `InsufficientResourceException`, `ResourceConflictException`, `ServiceUnavailableException` |
| `core/utils/` | `app/core/{datetime_utils.py, string_utils.py, youtube.py}` | `now_ict`, `VIETNAM_TZ`, slug/string helpers, YouTube URL parser |

---

## 3. Domain Module Ownership (`modules/`)

### 3.1 `modules/identity`
- **Entities & Value Objects**: `UserEntity`, `AuthSessionEntity`, `RefreshTokenEntity`, `ManageService` models (`ManageUser`, etc.).
- **ORM Models**: `User`, `Role`, `Permission`, `role_permissions`, `user_roles`, `AuthSession`, `RefreshToken`.
- **Interfaces**: `IUserRepository`, `IAuthSessionRepository`, `ITokenService`, `IManageService`, `IDUTAIManageCache`, `IGoogleOAuthClient`.
- **Use Cases & Services**: `GoogleAuthUseCase`, `LoginByManageAccountUseCase`, `LogoutUseCase`, `RefreshTokensUseCase`, `UserService`, `AuthSessionService`, `auth_roles`, `me` profile/overview use cases.
- **Infrastructure**: `UserRepository`, `AuthSessionRepository`, `TokenService`, `GoogleOAuthClient`, `DUTAIManageService`, `DUTAIManageCache`, `ProfileCache`.
- **DI**: `IdentityProvider`.

### 3.2 `modules/learning`
- **Entities & Value Objects**: `ModuleEntity`, `LessonEntity`, `LessonVideoEntity`, `LessonEssayQuestionEntity`, `LessonChunkEntity`, `lesson_source_hash`.
- **ORM Models**: `Module`, `Lesson`, `LessonVideo`, `LessonEssayQuestion`, `LessonChunk`.
- **Interfaces**: `IModuleRepository`, `ILessonRepository`, `ILessonVideoRepository`, `ILessonEssayQuestionRepository`, `ILessonChunkRepository`, `ILessonIndexQueue`, `IEmbeddingService`, `IRerankService`.
- **Use Cases & Services**: All `use_cases/modules/*` & `use_cases/lessons/*`, `LessonChunker`, `LessonEmbeddingIndexer`, `LessonIndexScheduler`.
- **Infrastructure**: `ModuleRepository`, `LessonRepository`, `LessonVideoRepository`, `LessonEssayQuestionRepository`, `LessonChunkRepository`, `ArqLessonIndexQueue`, `DutAiEmbeddingService`, `OpenAICompatibleEmbeddingService`, `LocalHashingEmbeddingService`, `DutAiRerankService`, `LocalRerankService`, `DisabledRerankService`.
- **DI**: `LearningProvider`.
- **Consumers**: `apps/api` (`modules.py`, `lessons.py` routers) AND `apps/worker/lesson_index`.

### 3.3 `modules/question_bank`
- **Entities & Value Objects**: `QuestionEntity`, `TagEntity`, `Difficulty`, `PoolType`, `QuestionType`.
- **ORM Models**: `Question`, `Tag`.
- **Interfaces**: `IQuestionRepository`, `ITagRepository`.
- **Use Cases & Services**: All `use_cases/questions/*`, `use_cases/tags/*`, `QuestionEmbeddingService`, `dtos/question_dtos.py` (`QuestionOptionDTO`).
- **Infrastructure**: `QuestionRepository`, `TagRepository`.
- **DI**: `QuestionBankProvider`.

### 3.4 `modules/pdf_import`
- **Entities & Value Objects**: `ImportSessionEntity`, `ImportSessionStatus`.
- **ORM Models**: `ImportSession`.
- **Interfaces**: `IImportSessionRepository`, `IPdfImportQueue`, `IPdfParserStrategy`.
- **Use Cases & Services**: API review/upload/commit use cases (`use_cases/pdf_import/*`), `ProcessPdfImportUseCase` (moved from `worker-pdf-import`), `PdfParserService`, `PDFAIParserService`, `dtos/pdf_import_dtos.py` (`ParsedQuestionPreview`).
- **Infrastructure**: `ImportSessionRepository`, `ArqPdfImportQueue`, `AIPdfParserStrategy` (moved from `worker-pdf-import`, loaded lazily or via worker DI so `api` does not import `opendataloader_pdf`/`paddleocr` at startup!).
- **DI**: `PdfImportProvider` (core/API) and `PdfImportWorkerProvider` (or lazy factory for `AIPdfParserStrategy` used by `apps/worker/pdf_import`).
- **Consumers**: `apps/api` (`pdf_import.py` router) AND `apps/worker/pdf_import`.

### 3.5 `modules/assessment`
- **Entities & Value Objects**: `ExamEntity`, `ExamQuestionEntity`, `AttemptEntity`, `AttemptAnswerEntity`, `FocusEventEntity`, `ShuffledExam`, `AttemptViolationEvent`.
- **ORM Models**: `Exam`, `ExamQuestion`, `Attempt`, `AttemptAnswer`, `FocusEvent`.
- **Interfaces**: `IExamRepository`, `IExamQuestionRepository`, `IAttemptRepository`, `IFocusEventRepository`.
- **Use Cases & Services**: All `use_cases/exams/*`, `use_cases/attempts/*`, `ScoringService`, `AttemptViolationHandler`, `AttemptNotFoundException`, `AttemptNotCompletedException`.
- **Infrastructure**: `ExamRepository`, `ExamQuestionRepository`, `AttemptRepository`, `FocusEventRepository`.
- **DI**: `AssessmentProvider`.

### 3.6 `modules/homework`
- **Entities & Value Objects**: `HomeworkEntity`, `HomeworkSubmissionEntity`, `HomeworkSubmissionFingerprintEntity`, `SubmissionType`, grading domain models (`HomeworkRubric`, `SourceFile`, `GradingAttempt`, `GradingRetryPolicy`, `fingerprints`, `errors`).
- **ORM Models**: `Homework`, `HomeworkSubmission`, `HomeworkSubmissionFingerprint`.
- **Interfaces**: `IHomeworkRepository`, `IHomeworkEvaluationQueue`, `IHomeworkGradingRepository`, `IHomeworkArtifactReader`, `ILLMClient`, `IHomeworkGradingEngine`, `IHomeworkNotifier`.
- **Use Cases & Services**: API homework use cases (`use_cases/homeworks/*`: submit, list, detail, create, delete, etc.), Worker grading use cases (`EvaluateHomeworkSubmissionUseCase`, `RegisterHomeworkUseCase`, `RetryStaleHomeworkUseCase`), retry policy.
- **Infrastructure**: `HomeworkRepository`, `ArqHomeworkEvaluationQueue`, `PostgresHomeworkGradingRepository`, `S3HomeworkArtifactReader`, `GeminiLLMClient`, `OpenAILLMClient`, `HomeworkGradingEngine`, `ManageHomeworkSubmissionNotifier`, `ManageWebhookClient` (moved from `app/infrastructure/services/manage_webhook.py`), `ArqHomeworkGradingQueue`, `archive_reader`.
- **DI**: `HomeworkProvider` (API/shared) + `HomeworkWorkerProvider` (worker grading engine/clients, or unified with optional LLM/archive wiring).
- **Consumers**: `apps/api` (`homeworks.py` router) AND `apps/worker/evaluate_homework`.

### 3.7 `modules/hackathon`
- **Entities & Value Objects**: `HackathonEntity`, `HackathonTaskEntity`, `HackathonTeamEntity`, `HackathonRegistrationEntity`, `HackathonSubmissionEntity`, `SubmissionStatus`, `HackathonLeaderboard` value objects.
- **ORM Models**: `Hackathon`, `HackathonTask`, `HackathonTeam`, `HackathonRegistration`, `HackathonSubmission`.
- **Interfaces**: `IHackathonRepository`, `IHackathonTaskRepository`, `IHackathonTeamRepository`, `IHackathonRegistrationRepository`, `IHackathonSubmissionRepository`, `IHackathonSubmissionStore`, `IHackathonLeaderboardCache`, `IHackathonEventSubscriber`, `ISubmissionQueue`, worker interfaces (`IArtifactStore`, `ICancellationToken`, `IEvaluator`, `ISubmissionEventPublisher`, `ISandbox`, `WorkerSubmissionRepository`).
- **Use Cases & Services**: All `use_cases/hackathon/*`, `EvaluateHackathonSubmissionUseCase` (moved from `worker-hackathon`), `HackathonLeaderboardDomainService`, `HackathonLeaderboardAppService`.
- **Infrastructure**: `Hackathon*Repository`, `MinIOHackathonSubmissionStore`, `RedisHackathonLeaderboardCache`, `RedisHackathonEventSubscriber`, `ArqSubmissionQueue`, `CsvEvaluator`, `DockerSandbox`, `MinioArtifactStore`, `PostgresWorkerSubmissionRepository`, `RedisCancellation`, `RedisEventPublisher`.
- **DI**: `HackathonProvider` (API) + `HackathonWorkerProvider` (worker sandbox/evaluator, avoiding `docker` SDK import in API!).
- **Consumers**: `apps/api` (`hackathon*.py` routers) AND `apps/worker/hackathon`.

### 3.8 `modules/gamification`
- **Entities & Value Objects**: `GameSessionEntity`, `GameSessionAnswerEntity`, `GameItem` value objects, `Gamification` value objects.
- **ORM Models**: `GameSession`, `GameSessionAnswer`.
- **Interfaces**: `IGameSessionRepository`, `IGameSessionAnswerRepository`, `IGameItemStrategy`.
- **Use Cases & Services**: All `use_cases/game/*`, `use_cases/leaderboard/*`, `GameHydrationService`, `GameItemRegistry`, `MicroscopeItemStrategy`, `TimeFreezeItemStrategy`, `TurnBuffItemStrategy`.
- **Infrastructure**: `GameSessionRepository`, `GameSessionAnswerRepository`, `GameLeaderboardCache`.
- **DI**: `GamificationProvider`.

### 3.9 `modules/comment`
- **Entities & Value Objects**: `CommentEntity`, `CommentReactionEntity`.
- **ORM Models**: `Comment`, `CommentReaction`.
- **Interfaces**: `ICommentRepository`, `ICommentReactionRepository`.
- **Use Cases**: `CreateCommentUseCase`, `DeleteCommentUseCase`, `GetCommentsUseCase`, `ToggleReactionUseCase`.
- **Infrastructure**: `CommentRepository`, `CommentReactionRepository`.
- **DI**: `CommentProvider`.

### 3.10 `modules/media`
- **Use Cases**: Upload use cases (`use_cases/uploads/*`).
- **Interfaces**: Consumes `core.storage.IS3Client`.
- **DI**: `MediaProvider`.

---

## 4. Delivery Applications (`apps/`) Ownership

| Runtime Application | Location | Responsibilities | Allowed Imports |
|---|---|---|---|
| HTTP API Server | `apps/api/` | `main.py`, `di.py` (composes `core` + `modules/*/di.py`), `deps.py`, `abac.py`, `exceptions.py`, `routers/*`, `schemas/*` | `core.*`, `modules.*`, `apps.api.*` (NEVER `apps.worker.*`) |
| Homework Eval Worker | `apps/worker/evaluate_homework/` | `arq_tasks.py` (`WorkerSettings`, startup/shutdown, job & cron dispatch), `scripts/retry_context_failures.py`, `Dockerfile` | `core.*`, `modules.homework.*` (NEVER `apps.api.*` or other workers) |
| Hackathon Eval Worker | `apps/worker/hackathon/` | `arq_tasks.py` (`WorkerSettings`, job dispatch), `Dockerfile` | `core.*`, `modules.hackathon.*` (NEVER `apps.api.*` or other workers) |
| Lesson Index Worker | `apps/worker/lesson_index/` | `arq_tasks.py` (`WorkerSettings`, job dispatch), `Dockerfile` | `core.*`, `modules.learning.*` (NEVER `apps.api.*` or other workers) |
| PDF Import Worker | `apps/worker/pdf_import/` | `arq_tasks.py` (`WorkerSettings`, job dispatch), `Dockerfile` | `core.*`, `modules.pdf_import.*`, `modules.question_bank.*` (NEVER `apps.api.*` or other workers) |
| Web Frontend | `apps/web/` | Next.js application (unchanged) | Consumes HTTP API OpenAPI contract only |

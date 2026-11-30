# Research: Worker-Graded Coding Submission Webhook

## Context & Scope

This research evaluates the technical strategy to eliminate premature webhook notifications from `SubmitHomeworkUseCase` upon submission file upload, moving webhook dispatch to the asynchronous grading worker (`worker-evaluate-homework`) upon evaluation completion with a unified passing threshold (`score >= 7.0`).

---

## Technical Decisions

### Decision 1: Relocating Webhook Dispatch from API Upload to Worker Lifecycle

- **Decision**: Remove the call to `dispatch_manage_submission_webhook` in `apps/api/app/application/use_cases/homeworks/submit_homework_uc.py`. Trigger webhook notifications inside `EvaluateHomeworkSubmissionUseCase` in the worker process after the grading result is persisted to PostgreSQL.
- **Rationale**:
  - The API submission endpoint should only be responsible for ingesting files and queueing jobs.
  - At the moment of upload, code has not been tested or graded; sending `is_passed=True` prematurely misleads the external management system.
  - The worker has the authoritative grading result (`score`, `is_pass`, `feedback`, `score_details`).
- **Alternatives Considered**:
  - *Fire-and-sync*: Keep upload webhook and send a second update webhook later. Rejected because the external management system treats `is_passed=True` as a completion event, causing race conditions and false course completions.
  - *Polling by Manage*: Manage periodically polls `GET /api/v1/homeworks/{slug}/submissions-for-sync`. While sync exists, webhooks provide real-time updates without polling overhead.

---

### Decision 2: Decoupled Worker Notification Interface (`IHomeworkSubmissionNotifier`)

- **Decision**: Define a domain protocol `IHomeworkSubmissionNotifier` in `worker_evaluate_homework/domain/interfaces.py`:
  ```python
  class IHomeworkSubmissionNotifier(Protocol):
      async def notify_graded(
          self,
          submission: SubmissionGradingRecord,
          homework: HomeworkGradingRecord,
          result: GradeResult,
      ) -> None: ...

      async def notify_failed(
          self,
          submission: SubmissionGradingRecord,
          homework: HomeworkGradingRecord,
          error: str,
      ) -> None: ...
  ```
  Implement `ManageHomeworkSubmissionNotifier` in `worker_evaluate_homework/infrastructure/manage_notifier.py` (calling `send_manage_submission_webhook`).
- **Rationale**:
  - Adheres strictly to Constitution Principle I (Lightweight DDD) by keeping application logic independent of HTTP client details.
  - Enables easy, non-networked unit testing in `test_homework_grading.py` by providing a mock/stub notifier.
  - Isolates error handling and timeout configurations away from core evaluation orchestration.
- **Alternatives Considered**:
  - *Directly calling `dispatch_manage_submission_webhook` in `EvaluateHomeworkSubmissionUseCase`*: Hard to test without monkeypatching `httpx`, tightly couples domain logic to global infrastructure functions.

---

### Decision 3: Unifying `is_passed` Evaluation at 7.0

- **Decision**: Set `is_passed = True` if and only if `result.score >= 7.0` (matching `settings.homework_grading_pass_score` and `result.is_pass`). If `score < 7.0`, `is_passed = False`.
- **Rationale**:
  - Both the internal database record (`homework_submissions.is_pass`), the sync endpoint (`/submissions-for-sync`), and the webhook payload will now report identical Boolean pass/fail values.
  - 7.0 is the official threshold defined in `apps/api/app/config.py` (`homework_grading_pass_score: ClassVar[float] = 7.0`).
- **Alternatives Considered**:
  - *Passing custom threshold per homework*: Currently all homeworks use the centralized standard passing score. Future per-homework rubric thresholds can still be passed through `result.is_pass`.

---

### Decision 4: Metadata Resolution (Lesson Slug & User Source)

- **Decision**: Extend `SubmissionGradingRecord` and `HomeworkGradingRecord` to include necessary webhook metadata:
  - `HomeworkGradingRecord`: add `lesson_id: UUID | None` and `lesson_slug: str | None`.
  - `SubmissionGradingRecord`: add `submitted_at: datetime`, `attempt_number: int`, `original_filename: str`, `user_source: str`.
  - In `PostgresHomeworkGradingRepository`:
    - `get_homework`: query `homeworks` and join/lookup `lessons.slug`.
    - `get_submission`: query `homework_submissions` and join/lookup `users.user_source`.
- **Rationale**:
  - Single database round-trip during submission and homework claims.
  - All data is read from existing relational tables (`lessons`, `users`) without requiring database schema changes or migrations.
  - Adheres to Constitution Principle V (In-memory derivation / minimal DB mutations).
- **Alternatives Considered**:
  - *Separate database queries in the notifier*: Adds unnecessary queries and transaction overhead.

---

### Decision 5: Non-Blocking Failure Resilience

- **Decision**: In `ManageHomeworkSubmissionNotifier`:
  - Use `httpx.AsyncClient` with a strict 5.0s timeout.
  - Catch all exceptions (`httpx.HTTPError`, network timeouts) and log with `logger.warning`.
  - Never allow webhook delivery errors to raise, fail, or roll back the grading transaction.
  - Skip webhook dispatch if `user_source != "MANAGE"` or `lesson_slug is None`.
- **Rationale**:
  - Grading persistence must take precedence over external notification delivery.
  - If Manage is temporarily unavailable, the submission remains correctly saved as `GRADED` in the database and will be synced whenever Manage calls `/submissions-for-sync`.
- **Alternatives Considered**:
  - *Queueing retry webhooks in Redis*: Adds unwarranted infrastructure complexity for a secondary notification channel that already has an idempotent pull sync endpoint (`/submissions-for-sync`).

---
description: "Task list for feature implementation: Worker-Graded Coding Submission Webhook"
---

# Tasks: Worker-Graded Coding Submission Webhook

**Input**: Design documents from `/specs/019-worker-coding-webhook/`  
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/)  
**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (`[US1]`, `[US2]`, `[US3]`, `[US4]`)
- Every task includes exact file paths in its description.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Prepare shared webhook delivery services accessible by worker and API.

- [x] T001 Export async `send_manage_submission_webhook` function in `apps/api/app/infrastructure/services/manage_webhook.py` to allow direct, awaitable invocations from worker services while retaining non-blocking `dispatch_manage_submission_webhook` for API routes.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core domain records, protocols, repository extensions, and infrastructure notifiers that MUST be complete before user story integration begins.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [x] T002 [P] Extend `HomeworkGradingRecord` with `lesson_id: UUID | None = None` and `lesson_slug: str | None = None`, and extend `SubmissionGradingRecord` with `submitted_at: datetime = field(default_factory=now_ict)`, `attempt_number: int = 1`, `original_filename: str = ""`, and `user_source: str = "MANAGE"` in `apps/worker/worker-evaluate-homework/worker_evaluate_homework/domain/models.py`.
- [x] T003 [P] Define `IHomeworkSubmissionNotifier` protocol with `notify_graded(submission, homework, result)` and `notify_failed(submission, homework, error)` in `apps/worker/worker-evaluate-homework/worker_evaluate_homework/domain/interfaces.py`.
- [x] T004 Update `PostgresHomeworkGradingRepository` in `apps/worker/worker-evaluate-homework/worker_evaluate_homework/infrastructure/postgres_repository.py` to populate `lesson_slug` (from `lessons` table) in `get_homework`, and populate `submitted_at`, `attempt_number`, `original_filename`, and `user_source` (from `users` table) in `get_submission`.
- [x] T005 Implement `ManageHomeworkSubmissionNotifier` in `apps/worker/worker-evaluate-homework/worker_evaluate_homework/infrastructure/manage_notifier.py` implementing `IHomeworkSubmissionNotifier`, building payloads complying with `contracts/manage-submission-webhook.json` and calling `send_manage_submission_webhook` with 5s timeout, warning logger, and `user_source == MANAGE` filtering.

**Checkpoint**: Foundation ready - user story implementation can now begin.

---

## Phase 3: User Story 1 - Verified Passing Coding Submission Notification (Priority: P1) 🎯 MVP

**Goal**: Stop firing webhooks on submission upload; instead, dispatch a verified webhook with `is_passed = True` when the background worker evaluates code with a score $\ge 7.0$.

**Independent Test**: Upload a submission scoring $\ge 7.0$. Verify that the upload API call sends no webhook, and upon worker grading completion, an external webhook is dispatched with `is_passed = True`, the final score, and exercise metadata.

### Implementation for User Story 1

- [x] T006 [P] [US1] Remove premature `dispatch_manage_submission_webhook` call from `apps/api/app/application/use_cases/homeworks/submit_homework_uc.py`.
- [x] T007 [P] [US1] Update unit tests in `apps/api/test/test_homework_use_cases.py` to assert that `SubmitHomeworkUseCase.execute` succeeds without triggering any webhook request.
- [x] T008 [P] [US1] Update `list_submissions_for_sync_by_lesson` in `apps/api/app/infrastructure/repositories/homeworks.py` to filter by `HomeworkSubmission.status == HomeworkSubmissionStatus.GRADED.value` so that only fully graded submissions are returned in sync queries.
- [x] T009 [P] [US1] Add unit test in `apps/api/test/test_homework_use_cases.py` verifying that `list_submissions_for_sync_by_lesson` excludes submissions in `UPLOADED` or `GRADING` status and only returns `GRADED` items.
- [x] T010 [US1] Integrate `IHomeworkSubmissionNotifier` into `EvaluateHomeworkSubmissionUseCase` in `apps/worker/worker-evaluate-homework/worker_evaluate_homework/application/use_cases/evaluate_submission.py` to invoke `notify_graded(submission, homework, result)` upon successful `save_submission_result`.
- [x] T011 [US1] Register and wire `ManageHomeworkSubmissionNotifier` into `EvaluateHomeworkSubmissionUseCase` on worker startup in `apps/worker/worker-evaluate-homework/worker_evaluate_homework/presentation/arq_tasks.py`.
- [x] T012 [P] [US1] Add unit test in `apps/worker/worker-evaluate-homework/test/test_homework_grading.py` verifying that grading a submission with score $\ge 7.0$ triggers `notify_graded` with `is_passed = True`.

**Checkpoint**: User Story 1 (MVP) is functional and independently testable. Upload sends no webhooks; passing grades emit verified webhooks.

---

## Phase 4: User Story 2 - Accurate Non-Passing Coding Submission Notification (Priority: P2)

**Goal**: Dispatch an external webhook with `is_passed = False` when the worker grades a submission with a score strictly below 7.0.

**Independent Test**: Upload a submission scoring $< 7.0$ (e.g. 5.0). Verify that upon worker completion, a webhook is sent with `is_passed = False` and `score = 5.0`.

### Implementation for User Story 2

- [x] T013 [US2] Verify and enforce in `ManageHomeworkSubmissionNotifier` in `apps/worker/worker-evaluate-homework/worker_evaluate_homework/infrastructure/manage_notifier.py` that `is_passed` is set to `False` whenever `result.score < 7.0` (matching `result.is_pass`).
- [x] T014 [P] [US2] Add unit test in `apps/worker/worker-evaluate-homework/test/test_homework_grading.py` asserting that grading a submission with score $< 7.0$ triggers `notify_graded` with `is_passed = False` and the actual evaluated score.

**Checkpoint**: User Stories 1 and 2 work independently: scores $\ge 7.0$ report passed, scores $< 7.0$ report non-passed.

---

## Phase 5: User Story 3 - Resilient Final Failure Notification (Priority: P3)

**Goal**: Dispatch an external webhook with `is_passed = False` and score `0.0` when a submission hits a permanent unrecoverable failure.

**Independent Test**: Process a corrupted archive or unrecoverable error marking the submission as `FAILED`. Verify a webhook is dispatched with `is_passed = False` and `score = 0.0`.

### Implementation for User Story 3

- [x] T015 [US3] In `EvaluateHomeworkSubmissionUseCase` in `apps/worker/worker-evaluate-homework/worker_evaluate_homework/application/use_cases/evaluate_submission.py`, call `notify_failed(submission, homework, str(failure))` whenever `save_submission_error` is called with `final=True`.
- [x] T016 [P] [US3] Add unit test in `apps/worker/worker-evaluate-homework/test/test_homework_grading.py` asserting that unrecoverable failures trigger `notify_failed` resulting in a webhook with `is_passed = False`, `score = 0.0`, and failure description.

**Checkpoint**: User Story 3 complete. Submissions with permanent errors do not leave external management records hanging in pending status.

---

## Phase 6: User Story 4 - Re-evaluation and Retry Synchronization (Priority: P4)

**Goal**: Guarantee that retryable transient errors do not fire duplicate webhooks, while final re-evaluations emit fresh updated webhooks.

**Independent Test**: Trigger evaluation with a retryable transient failure; verify zero webhooks are sent during retry delay. Trigger re-grading; verify updated webhook is dispatched on completion.

### Implementation for User Story 4

- [x] T017 [US4] Verify in `EvaluateHomeworkSubmissionUseCase` in `apps/worker/worker-evaluate-homework/worker_evaluate_homework/application/use_cases/evaluate_submission.py` that retryable exceptions (`final=False`) bypass `notify_failed`, dispatching webhooks only upon definitive completion.
- [x] T018 [P] [US4] Add unit test in `apps/worker/worker-evaluate-homework/test/test_grading_retry_use_cases.py` asserting that retryable errors do not invoke any notifier methods.

**Checkpoint**: All user stories complete and verified.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Quality checks, network resilience verification, linting, and full regression test execution.

- [x] T019 [P] Verify timeout resilience in `apps/worker/worker-evaluate-homework/worker_evaluate_homework/infrastructure/manage_notifier.py` when Manage service is unreachable or returns HTTP errors, ensuring no transaction rollback occurs.
- [x] T020 Run project linting and formatting via `uv run ruff check apps/api apps/worker --fix`.
- [x] T021 Run full test suite regression covering API and worker: `uv run pytest apps/api/test/ apps/worker/worker-evaluate-homework/test/`.

---

## Dependencies & Execution Order

### Phase Dependencies

```mermaid
flowchart TD
    Setup["Phase 1: Setup (T001)"] --> Foundation["Phase 2: Foundational (T002-T005)"]
    Foundation --> US1["Phase 3: US1 - Passing Webhook MVP (T006-T012)"]
    US1 --> US2["Phase 4: US2 - Non-Passing Webhook (T013-T014)"]
    US1 --> US3["Phase 5: US3 - Failure Webhook (T015-T016)"]
    US1 --> US4["Phase 6: US4 - Retry Isolation (T017-T018)"]
    US2 --> Polish["Phase 7: Polish & Regression (T019-T021)"]
    US3 --> Polish
    US4 --> Polish
```

- **Setup (Phase 1)**: Independent, can start immediately.
- **Foundational (Phase 2)**: Depends on Setup completion — BLOCKS all user stories.
- **User Story 1 (Phase 3 - MVP)**: Can start after Foundational phase completes.
- **User Stories 2, 3, 4**: Can proceed in parallel or sequentially once US1 integration is established.
- **Polish (Phase 7)**: Depends on all user stories completing.

---

## Parallel Execution Examples

### Parallel Group 1: Foundational Models & Protocols
- `T002`: Domain model updates in `worker_evaluate_homework/domain/models.py`
- `T003`: Notifier protocol definition in `worker_evaluate_homework/domain/interfaces.py`

### Parallel Group 2: US1 Upload Cleanup & Test
- `T006`: Remove webhook call in `apps/api/app/application/use_cases/homeworks/submit_homework_uc.py`
- `T007`: Test submit without webhook in `apps/api/test/test_homework_use_cases.py`

### Parallel Group 3: Story Tests
- `T010`: Unit test for passing webhook ($\ge 7.0$)
- `T012`: Unit test for non-passing webhook ($< 7.0$)
- `T014`: Unit test for final failure webhook ($0.0$)
- `T016`: Unit test for retry suppression in `test_grading_retry_use_cases.py`

---

## Implementation Strategy

### MVP First (User Story 1 Only)
1. Complete Phase 1 (Setup: `send_manage_submission_webhook`).
2. Complete Phase 2 (Foundational: domain records, protocol, repo, notifier).
3. Complete Phase 3 (US1: remove upload webhook, connect worker notifier, verify pass at 7.0).
4. **STOP and VALIDATE**: Run `uv run pytest apps/worker/worker-evaluate-homework/test/test_homework_grading.py` and `uv run pytest apps/api/test/test_homework_use_cases.py`.

### Incremental Delivery
1. Add User Story 2: Explicit $< 7.0$ pass/fail mapping.
2. Add User Story 3: Final failure notifications.
3. Add User Story 4: Retry suppression.
4. Execute Polish (Phase 7) for full regression pass.

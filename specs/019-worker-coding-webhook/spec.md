# Feature Specification: Worker-Graded Coding Submission Webhook

**Feature Branch**: `019-worker-coding-webhook`

**Created**: 2026-11-30

**Status**: Draft

**Input**: User description: "Hãy chỉnh sửa lại SubmitHomeworkUseCase không gọi webhook mà khi worker chấm xong thì worker sẽ gọi webhook và is_passed sẽ là 7.0 để thống nhất"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Verified Passing Coding Submission Notification (Priority: P1)

A learner enrolled via the external management system (Manage) submits their coding homework for automated evaluation. The file is accepted and queued without premature notifications. Once the background grading worker completes evaluating the code and awards a score meeting or exceeding the passing threshold (≥ 7.0 / 10.0), the system dispatches a completion webhook to the external management system with `is_passed = True`, the final numerical score, and evaluation metadata.

**Why this priority**: Core value delivering accurate, verified completion notifications to the management system so learners only receive passing credit when their code truly satisfies academic standards.

**Independent Test**: Upload a valid coding submission that scores ≥ 7.0. Verify no webhook is dispatched during the upload API call, and verify that upon worker grading completion, an external webhook is dispatched with `is_passed = True` and the awarded score.

**Acceptance Scenarios**:

1. **Given** a learner belonging to the external management system submits a coding assignment, **When** the upload API completes successfully, **Then** the submission is saved with grading status and no submission webhook is dispatched.
2. **Given** a queued coding submission in grading progress, **When** the background evaluation worker evaluates the submission with a final score ≥ 7.0, **Then** the system dispatches a completion webhook containing `is_passed = True`, the final score, submission ID, attempt count, and exercise details to the external management system.

---

### User Story 2 - Accurate Non-Passing Coding Submission Notification (Priority: P2)

A learner submits code that does not satisfy required rubric criteria, resulting in a score below the passing threshold (< 7.0 / 10.0). Once the evaluation completes, the worker updates the submission record and dispatches a completion webhook to the external management system with `is_passed = False` along with the actual score and feedback details.

**Why this priority**: Prevents premature or unwarranted course progression for learners who have not yet met the mastery threshold, enabling the management system to accurately reflect the learner's need for revision.

**Independent Test**: Upload a submission that scores < 7.0 (e.g. 5.0). Verify that upon worker completion, a webhook is sent with `is_passed = False` and score = 5.0.

**Acceptance Scenarios**:

1. **Given** a coding submission being evaluated by the background worker, **When** the evaluation yields a score strictly less than 7.0, **Then** the external management system receives a completion webhook with `is_passed = False` and the evaluated score.

---

### User Story 3 - Resilient Final Failure Notification (Priority: P3)

A submission encounters an unrecoverable failure during evaluation (such as an empty/corrupted archive, unparsable code files, or non-retryable processing failure) that marks the submission as permanently failed. The worker dispatches a webhook with `is_passed = False` and score 0.0 to ensure the external management system does not remain indefinitely in a pending state.

**Why this priority**: Ensures system state synchronization even during failure edge cases, preventing orphaned pending states in external integrations.

**Independent Test**: Process a corrupted submission that triggers a final failure status. Verify that the worker dispatches a webhook with `is_passed = False` and score 0.0.

**Acceptance Scenarios**:

1. **Given** a submission that fails evaluation unrecoverably, **When** the worker records a final failure status, **Then** a completion webhook is dispatched with `is_passed = False`, score = 0.0, and error details.

---

### User Story 4 - Re-evaluation and Retry Synchronization (Priority: P4)

An educator or automated recovery process triggers a re-evaluation of an existing submission. When the worker re-grades the submission, it dispatches an updated webhook with the latest score and recalculated `is_passed` flag.

**Why this priority**: Guarantees that any regraded score propagates accurately to external management systems.

**Independent Test**: Trigger a re-evaluation of a previously graded submission; verify an updated webhook is emitted upon new grading completion.

**Acceptance Scenarios**:

1. **Given** an existing submission undergoing re-grading, **When** the worker successfully saves the new evaluation, **Then** an updated webhook is dispatched reflecting the new score and corresponding `is_passed` outcome.

---

### Edge Cases

- **Non-Management Learners**: Learners with accounts not originating from the external management system (`user_source != MANAGE`) MUST NOT trigger webhook dispatches upon evaluation completion.
- **External Webhook Service Outage**: If the external management webhook endpoint is temporarily unreachable or returns an HTTP error, the grading worker MUST log a warning and complete the database transaction without failing the saved grading result.
- **Exact Threshold Boundary**: A score of exactly 7.00 MUST evaluate to `is_passed = True` (condition is `score >= 7.0`).
- **Unlinked Homework**: If a homework item is not linked to a lesson (`lesson_id is None`) or lesson has no slug, webhook dispatch is safely bypassed with an informational log.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The submission upload workflow (`SubmitHomeworkUseCase`) MUST NOT dispatch any webhook notification to the external management system upon submission creation.
- **FR-002**: The submission upload workflow MUST continue to persist the submission record and enqueue it for background evaluation.
- **FR-003**: The background homework grading worker MUST dispatch an external completion webhook immediately after successfully saving the finalized evaluation result.
- **FR-004**: The external completion webhook payload MUST set `is_passed = True` if and only if the final evaluated score is greater than or equal to 7.0 (`score >= 7.0`).
- **FR-005**: The external completion webhook payload MUST set `is_passed = False` if the final evaluated score is strictly less than 7.0 (`score < 7.0`).
- **FR-006**: When a submission transitions to a permanent failure status (`status = FAILED`), the worker MUST dispatch a completion webhook with `is_passed = False` and score `0.0`.
- **FR-007**: Webhook notifications MUST only be dispatched for learners whose user source is identified as the external management system (`user_source == MANAGE`).
- **FR-008**: The webhook payload MUST include `lesson_slug`, `user_id`, `type = "CODING"`, `submitted_at`, `is_passed`, `exercise_id`, `exercise_title`, `submission_id`, `attempt_number`, `score`, and `details`.
- **FR-009**: Webhook dispatch MUST execute asynchronously or in a non-blocking background task so that network delays or external server errors do not delay grading worker throughput.
- **FR-010**: Any network or HTTP error encountered during webhook delivery MUST be captured and logged without rolling back or invalidating the persisted grading result in the database.
- **FR-011**: The synchronization endpoint (`GET /api/v1/homeworks/{lesson_slug}/submissions-for-sync`) MUST strictly filter and return only submissions that have completed grading (`status == "GRADED"`). Submissions currently in pending upload (`UPLOADED`) or in-progress evaluation (`GRADING`) MUST NOT be included in sync responses.

### Key Entities

- **Homework Submission**: Represents a learner's submitted assignment attempt, tracking its lifecycle status (`UPLOADED`, `GRADING`, `GRADED`, `FAILED`), score, pass status (`is_pass`), and metadata.
- **Grading Result**: The outcome generated by the evaluation engine, containing criteria breakdown, feedback, total score, and `is_pass` indicator.
- **Management Webhook Event**: The asynchronous notification contract transmitted to the external management system to report submission status changes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of webhook events for coding submissions reflect post-grading evaluated scores rather than unverified upload events.
- **SC-002**: 100% of submissions with an evaluated score ≥ 7.0 report `is_passed = True` in both database records and external webhook events.
- **SC-003**: 100% of submissions with an evaluated score < 7.0 report `is_passed = False` in external webhook events.
- **SC-004**: Zero premature completion webhooks are dispatched during the initial file submission API call.
- **SC-005**: Submission API upload response time is decoupled from external webhook network latency.

## Assumptions

- The passing score threshold is unified at 7.0 across both the grading engine and the webhook payload, aligned with `settings.homework_grading_pass_score = 7.0`.
- The webhook endpoint schema on the external management system accepts `is_passed: bool`, `score: float | None`, and `type: "CODING"`.
- The worker process has access to configuration settings (`MANAGE_BASE_URL`, `QUIZ_WEBHOOK_SECRET`) required to sign and transmit webhooks.
- In-flight retries of transient grading errors do not fire webhooks until either a successful graded result or a final failure is determined.

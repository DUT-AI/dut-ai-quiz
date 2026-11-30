# Data Model: Worker-Graded Coding Submission Webhook

## Overview

This document defines the entity representations, domain records, and state transitions used to deliver verified grading notifications from the worker to the external management system.

No database migrations are required; all required attributes already exist in the PostgreSQL schema.

---

## Domain Models (Worker)

### 1. `SubmissionGradingRecord`
Represents the in-memory submission data consumed during the grading lifecycle.

```python
@dataclass(frozen=True, slots=True)
class SubmissionGradingRecord:
    id: UUID
    homework_id: UUID
    user_id: int
    object_key: str
    status: str
    score: float | None
    submitted_at: datetime
    attempt_number: int = 1
    original_filename: str = ""
    user_source: str = "MANAGE"
```

| Field | Type | Description | Source Column |
|---|---|---|---|
| `id` | `UUID` | Unique submission identifier | `homework_submissions.id` |
| `homework_id` | `UUID` | Reference to assignment | `homework_submissions.homework_id` |
| `user_id` | `int` | Student user ID | `homework_submissions.user_id` |
| `object_key` | `str` | Storage key for uploaded archive | `homework_submissions.object_key` |
| `status` | `str` | Lifecycle status (`UPLOADED`, `GRADING`, `GRADED`, `FAILED`) | `homework_submissions.status` |
| `score` | `float \| None` | Evaluated score | `homework_submissions.score` |
| `submitted_at` | `datetime` | Submission timestamp | `homework_submissions.submitted_at` |
| `attempt_number` | `int` | Current attempt counter | `homework_submissions.attempt_number` |
| `original_filename` | `str` | Original file name uploaded | `homework_submissions.original_filename` |
| `user_source` | `str` | Student origin (`MANAGE`, `INTERNAL`, `GOOGLE`) | `users.user_source` |

---

### 2. `HomeworkGradingRecord`
Represents the assignment metadata required for rubric evaluation and webhook dispatching.

```python
@dataclass(frozen=True, slots=True)
class HomeworkGradingRecord:
    id: UUID
    title: str
    description: str
    attachment_key: str | None
    grading_rubric: dict[str, Any] | None
    lesson_id: UUID | None = None
    lesson_slug: str | None = None
```

| Field | Type | Description | Source Column |
|---|---|---|---|
| `id` | `UUID` | Unique homework ID | `homeworks.id` |
| `title` | `str` | Exercise title | `homeworks.title` |
| `description` | `str` | Exercise description | `homeworks.description` |
| `attachment_key` | `str \| None` | Solution/test archive key | `homeworks.attachment_key` |
| `grading_rubric` | `dict \| None` | Parsed criteria rubric | `homeworks.grading_rubric` |
| `lesson_id` | `UUID \| None` | Parent lesson ID | `homeworks.lesson_id` |
| `lesson_slug` | `str \| None` | URL slug of parent lesson | `lessons.slug` |

---

### 3. `GradeResult`
The immutable grading outcome produced by `HomeworkGradingEngine`.

```python
@dataclass(frozen=True, slots=True)
class GradeResult:
    is_pass: bool
    score: float
    feedback: str
    score_details: list[dict[str, Any]]
```

- **Pass Condition**: `is_pass = score >= 7.0` (evaluated against `settings.homework_grading_pass_score`).
- **Score Scale**: `0.0` to `10.0`, rounded to 2 decimal places.

---

## State Lifecycle & Webhook Events

```mermaid
stateDiagram-v2
    [*] --> UPLOADED: SubmitHomeworkUseCase (No Webhook)
    UPLOADED --> GRADING: Worker Claims Job
    
    state GRADING {
        [*] --> Evaluating
        Evaluating --> Evaluated: LLM Success
        Evaluating --> RetryableError: Transient Error
        Evaluating --> FatalError: Non-retryable Error
    }
    
    Evaluated --> GRADED: Save Result
    note right of GRADED
        Webhook Dispatched:
        - score: actual score
        - is_passed: score >= 7.0
    end note
    
    FatalError --> FAILED: Final Failure
    note right of FAILED
        Webhook Dispatched:
        - score: 0.0
        - is_passed: false
    end note
    
    RetryableError --> GRADING: Backoff Retry (No Webhook)
```

### Event Trigger Matrix

| Event Trigger | Source | Payload `is_passed` | Payload `score` | Webhook Sent? |
|---|---|---|---|---|
| File Upload | `SubmitHomeworkUseCase` | N/A | None | **NO** (Removed) |
| Successful Evaluation ($\ge 7.0$) | Worker `save_submission_result` | **`true`** | e.g. `8.5` | **YES** |
| Successful Evaluation ($< 7.0$) | Worker `save_submission_result` | **`false`** | e.g. `5.0` | **YES** |
| Final Fatal Failure | Worker `save_submission_error` | **`false`** | `0.0` | **YES** |
| Transient Error (Retrying) | Worker `save_submission_error` | N/A | None | **NO** |
| Non-Manage Learner (`user_source != MANAGE`) | Any | N/A | N/A | **NO** (Filtered out) |

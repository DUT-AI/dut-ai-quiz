# Quickstart & Validation Guide: Worker-Graded Coding Submission Webhook

## Overview

This guide outlines runnable verification scenarios to validate that coding homework submissions do not emit webhooks upon upload, but correctly dispatch webhooks with `is_passed` determined by whether the evaluation score meets or exceeds 7.0 ($\ge 7.0$).

---

## Prerequisites

1. Active Python environment managed with `uv`.
2. PostgreSQL and Redis services running (or local docker compose).
3. Environment variables configured in `.env` (including `MANAGE_BASE_URL` and `QUIZ_WEBHOOK_SECRET`).

---

## Validation Scenarios

### Scenario 1: Upload Submission Does NOT Trigger Webhook

* **Goal**: Prove that `SubmitHomeworkUseCase` does not invoke webhook dispatch upon student upload.
* **Command**:
  ```bash
  uv run pytest apps/api/test/test_homework_use_cases.py -k "test_submit_homework"
  ```
* **Expected Outcome**:
  - The submission is created with `status = "GRADING"` (or `"UPLOADED"`).
  - The evaluation job is enqueued to Redis.
  - No HTTP request is sent to `MANAGE_BASE_URL`.

---

### Scenario 2: Worker Grades Passing Submission ($\ge 7.0$)

* **Goal**: Prove that when worker evaluates a submission with score $\ge 7.0$, a webhook is sent with `is_passed = True`.
* **Command**:
  ```bash
  uv run pytest apps/worker/worker-evaluate-homework/test/test_homework_grading.py -k "test_webhook_passing"
  ```
* **Expected Outcome**:
  - Evaluation completes with score e.g. `8.5`.
  - Notifier dispatches webhook to Manage with payload:
    - `"is_passed": true`
    - `"score": 8.5`
    - `"type": "CODING"`

---

### Scenario 3: Worker Grades Non-Passing Submission ($< 7.0$)

* **Goal**: Prove that when worker evaluates a submission with score $< 7.0$, a webhook is sent with `is_passed = False`.
* **Command**:
  ```bash
  uv run pytest apps/worker/worker-evaluate-homework/test/test_homework_grading.py -k "test_webhook_failing"
  ```
* **Expected Outcome**:
  - Evaluation completes with score e.g. `5.0`.
  - Notifier dispatches webhook to Manage with payload:
    - `"is_passed": false`
    - `"score": 5.0`
    - `"type": "CODING"`

---

### Scenario 4: Worker Handles Unrecoverable Failure

* **Goal**: Prove that a corrupted submission marked as final failure dispatches a webhook with `is_passed = False` and `score = 0.0`.
* **Command**:
  ```bash
  uv run pytest apps/worker/worker-evaluate-homework/test/test_homework_grading.py -k "test_webhook_permanent_failure"
  ```
* **Expected Outcome**:
  - Submission status becomes `FAILED`.
  - Notifier dispatches webhook to Manage with:
    - `"is_passed": false`
    - `"score": 0.0`

---

### Scenario 5: Sync Endpoint Only Returns Completed Submissions (`GRADED`)

* **Goal**: Prove that `GET /api/v1/homeworks/{lesson_slug}/submissions-for-sync` excludes submissions in `UPLOADED` or `GRADING` state and only returns submissions with `status = GRADED`.
* **Command**:
  ```bash
  uv run pytest apps/api/test/test_homework_use_cases.py -k "test_list_submissions_for_sync"
  ```
* **Expected Outcome**:
  - In-flight/un-graded submissions are omitted from the sync response.
  - Only evaluated submissions (`status = "GRADED"`) with determined scores are returned.

---

### Scenario 6: Full Regression & Code Quality Gate

* **Goal**: Verify overall linting and test suite pass without regressions.
* **Commands**:
  ```bash
  uv run ruff check apps/api apps/worker
  uv run pytest apps/api/test/test_user_source_and_webhook.py
  uv run pytest apps/worker/worker-evaluate-homework/test/
  ```
* **Expected Outcome**:
  - 0 lint errors, all tests pass.

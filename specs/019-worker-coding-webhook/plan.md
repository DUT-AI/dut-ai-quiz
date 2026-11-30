# Implementation Plan: Worker-Graded Coding Submission Webhook

**Branch**: `019-worker-coding-webhook` | **Date**: 2026-11-30 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/019-worker-coding-webhook/spec.md`

## Summary

Decouple coding submission webhook notifications from the file upload flow (`SubmitHomeworkUseCase`), relocating the webhook dispatch to the background evaluation worker (`worker-evaluate-homework`). When the worker finalizes grading, it transmits an external webhook to the management system with `is_passed = True` if and only if the evaluated score satisfies the passing threshold ($\ge 7.0$), or `is_passed = False` if $< 7.0$ or upon unrecoverable grading failures. Additionally, filter the periodic synchronization endpoint (`GET /api/v1/homeworks/{lesson_slug}/submissions-for-sync`) to return only submissions that have completed grading (`status == "GRADED"`), excluding in-flight or un-evaluated submissions.

## Technical Context

**Language/Version**: Python 3.11+  
**Primary Dependencies**: FastAPI, SQLModel / SQLAlchemy, Dishka, `arq` (Redis background worker), `httpx` (async HTTP client), Pydantic v2  
**Storage**: PostgreSQL (tables `homework_submissions`, `homeworks`, `lessons`, `users`)  
**Testing**: `pytest` (`uv run pytest`)  
**Target Platform**: Linux container / macOS local environment  
**Project Type**: Monorepo with web service (`apps/api`) and background worker (`apps/worker/worker-evaluate-homework`)  
**Performance Goals**: Decouple submission upload latency by 100% from external webhook delivery; non-blocking asynchronous webhook delivery in worker with 5s timeout  
**Constraints**: Zero database schema migrations; no breaking changes to `SubmitHomeworkUseCase` interface; graceful exception handling so webhook network failures never roll back persisted grading records  
**Scale/Scope**: Impacts all coding submissions originating from the external management system (`UserSource.MANAGE`)  

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Gate / Principle | Status | Notes |
|---|---|---|
| **I. Lightweight DDD** | **PASS** | `SubmitHomeworkUseCase` (Application) stripped of external webhook call; worker domain gains decoupled `IHomeworkSubmissionNotifier` (Domain Protocol) implemented in infrastructure (`ManageHomeworkSubmissionNotifier`). |
| **II. Single Source of Truth API Contracts** | **PASS** | No public REST API schema changes; external webhook payload contract strictly documented in `contracts/manage-submission-webhook.json`. |
| **III. Feature-First Frontend Architecture** | **N/A** | Backend & worker only; no frontend UI changes. |
| **IV. Test-Driven Verification & Quality Gates** | **PASS** | Unit tests in `test_homework_use_cases.py` verify no webhook on submit; unit tests in `test_homework_grading.py` verify pass/fail webhook dispatch at 7.0. |
| **V. Authority & Timing Separation** | **PASS** | Pass/fail evaluation authority is unified in the evaluation worker at $\ge 7.0$, consistent with DB `is_pass` and sync endpoint. |

## Project Structure

### Documentation (this feature)

```text
specs/019-worker-coding-webhook/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   └── manage-submission-webhook.json
└── checklists/
    └── requirements.md  # Requirements quality checklist
```

### Source Code (repository root)

```text
apps/api/
├── app/
│   ├── application/
│   │   └── use_cases/homeworks/
│   │       └── submit_homework_uc.py     # Remove premature webhook dispatch
│   └── infrastructure/
│       └── services/
│           └── manage_webhook.py         # Provide async send_manage_submission_webhook
└── test/
    └── test_homework_use_cases.py        # Verify upload doesn't fire webhook

apps/worker/worker-evaluate-homework/
├── worker_evaluate_homework/
│   ├── domain/
│   │   ├── interfaces.py                 # IHomeworkSubmissionNotifier protocol
│   │   └── models.py                     # Extended records (lesson_slug, user_source)
│   ├── application/
│   │   └── use_cases/
│   │       └── evaluate_submission.py    # Trigger notifier on graded/failed
│   ├── infrastructure/
│   │   ├── manage_notifier.py            # ManageHomeworkSubmissionNotifier implementation
│   │   └── postgres_repository.py        # Populate lesson_slug and user_source in records
│   └── presentation/
│       └── arq_tasks.py                  # Wire notifier into evaluate_use_case
└── test/
    └── test_homework_grading.py          # Verify worker webhook dispatch logic
```

**Structure Decision**: Monorepo split between `apps/api` (cleaning up submission use case) and `apps/worker/worker-evaluate-homework` (adding notifier and repository query extensions).

## Complexity Tracking

> **No Constitution violations detected. Table intentionally left empty.**

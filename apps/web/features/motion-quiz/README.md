# Motion Quiz

Camera and pose recognition run in the browser. Questions, grading, score and
saved answers use the existing authenticated game API and its configured database.
There is no production mock-data fallback and no database connection in the browser.

## Boundaries

- `contracts/`: shared `PoseEngine`, frame/action types, validation at the external CV boundary.
- `cv/domain/`: landmark geometry, smoothing and eight action classifiers. No React, camera or SDK imports.
- `cv/infrastructure/`: camera lifecycle, MediaPipe SDK, model loading and video scheduling.
- `application/`: camera lifecycle through `PoseEngine`; game-session lifecycle,
  submission locking and retry reconciliation through `MotionGameGateway`.
- `engine/`: question/action mapping, confidence filtering and continuous 1.5-second hold confirmation.
- `queries.ts`: TanStack Query reads using the shared game cache keys.
- `hooks/`: compose CV, application sessions and the controller; the gateway adapter
  reuses `features/game/queries.ts` mutations and generated `features/game/types.ts`.
- `components/` and `presentation/`: video, skeleton projection, action instructions and feedback.

The CV implementation and skeleton renderer were adapted from `quiz-motion`.
They consume this project's existing contracts, with no dependency on the source
repository, its mock game gateway, framework configuration or backend.

## Usage

Open a lesson's **Bài tập → Game vui**, or select a real lesson at `/motion-preview`.
Sign in normally. Click **Play**, then **Bật camera** and allow access.
Keep your head, hands and hips in frame. Each
question maps four options to four distinct actions; the displayed guide uses
the same mapping as the controller. Hold the matching action for 1.5 seconds to
submit. With the camera off, select an option and click **Xác nhận đáp án**.

## Game API and persistence

Session application, gateway, queries and the React adapter are shared with
Fruit Slash under `features/game/`. Existing motion import paths re-export those
implementations; motion's default clock/submit behavior is unchanged. Fruit
mode alone defers its clock until the graphics are ready.

- Opening the page only reads `GET /api/v1/game/sessions/active?lesson_slug=…`.
- Play checks for an active session again and resumes it; only a 404 permits
  `POST /api/v1/game/sessions`. Existing arena and motion gameplay share the same
  user/lesson session under the current backend model.
- Submit uses `PATCH /api/v1/game/sessions/{id}/answers` with real question/option
  IDs and elapsed seconds. The backend grades, applies rewards/lives and stores
  `game_session_answers` plus session progress. Shield/double-points are off.
- The UI displays server results before enabling Next. A timeout submits the
  existing backend's empty-option convention. No unanswered-question skipping.
- On an uncertain answer response, retry first reads `GET /sessions/{id}`. If the
  server advanced or completed, reconcile without writing again; otherwise send
  the retained payload, including the original elapsed time.
- Leaving Play releases the camera while retaining the session. The question
  clock continues; reopening the same question does not reset elapsed time.
- The current controller requires exactly four distinct, nonblank option IDs.
  Malformed/missing questions and API/authentication failures show an error.

Database configuration remains in the API's existing environment settings. The
web uses the existing API base/proxy and cookie authentication; no new `.env.local`
or credentials are needed for this feature.

### Dev database prerequisite

Read-only audit on 2026-11-28: `quizdb_dev` has 486 GAME questions (485 with four
options, one with three). Role `dutai_dev` can read questions/lessons and write
game sessions, but lacks SELECT/INSERT on `public.game_session_answers`. The DB
owner must grant those permissions before real answer submission can succeed:

```sql
GRANT SELECT, INSERT ON TABLE public.game_session_answers TO dutai_dev;
```

The existing lesson pages also need SELECT on `lesson_videos` and
`lesson_essay_questions`; both were missing in the same audit:

```sql
GRANT SELECT ON TABLE public.lesson_videos, public.lesson_essay_questions TO dutai_dev;
```

These are
environment permissions, not client-side workarounds. No grants or data changes
are made by this integration.

**Tắt camera**, leaving Play, leaving the page, hiding the tab or device failure
releases the stream and model. Starting again creates fresh resources. Camera
permission or model-loading errors offer retry. Camera access needs localhost or HTTPS.

The SDK is lazy-loaded on camera activation. Model and WASM are served from
`public/mediapipe`, never a CDN. See `public/mediapipe/ASSETS.md` for provenance,
licenses and SHA-256 hashes. Frames stay in the browser; there is no video upload.

## Verification

From `apps/web`:

```powershell
npm run test:motion
npm run type-check
npm run dev
# In another terminal, with the dev server running:
npm run test:motion:browser
```

Browser tests use test-only HTTP fixtures, a synthetic camera and the real local MediaPipe model/WASM.
Set `MOTION_TEST_BASE_URL` to test another local port. Tests cover loading,
inference, permission denial/retry, stop, exit, tab hiding, late startup, API IDs,
resume/create, grading/results, timeout, retry reconciliation and auth/empty errors.
Unit tests cover classifiers, model hashes, cancellation, controller, hook and game
application orchestration. Tests never create sessions or answers in the dev DB.
Real-person recognition accuracy and device performance still need camera QA.

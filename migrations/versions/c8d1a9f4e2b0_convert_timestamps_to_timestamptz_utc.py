"""convert naive ICT timestamps to TIMESTAMPTZ (UTC)

Revision ID: c8d1a9f4e2b0
Revises: ccd2a6fc74bb
Create Date: 2026-12-20

Notes:
- Converts all 40 existing `timestamp without time zone` columns (stored in naive
  Asia/Ho_Chi_Minh / ICT) to `timestamp with time zone` using
  `AT TIME ZONE 'Asia/Ho_Chi_Minh'`, preserving the exact real-world instant in UTC.
- Leaves `auth_refresh_tokens.used_at`, `auth_sessions.expires_at`,
  `auth_sessions.revoked_at`, and `game_session_answers.answered_at` untouched
  because they are already `TIMESTAMPTZ` (and `answered_at` was written under the
  database's `Asia/Ho_Chi_Minh` session timezone).
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c8d1a9f4e2b0"
down_revision: str | None = "ccd2a6fc74bb"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NAIVE_ICT_COLUMNS: tuple[tuple[str, str], ...] = (
    ("attempts", "started_at"),
    ("attempts", "completed_at"),
    ("attempts", "expires_at"),
    ("comment_reactions", "created_at"),
    ("comments", "created_at"),
    ("comments", "updated_at"),
    ("exams", "start_time"),
    ("exams", "end_time"),
    ("focus_events", "received_at"),
    ("game_sessions", "started_at"),
    ("game_sessions", "completed_at"),
    ("hackathon_registrations", "registered_at"),
    ("hackathon_submissions", "created_at"),
    ("hackathon_submissions", "updated_at"),
    ("hackathon_tasks", "created_at"),
    ("hackathon_tasks", "updated_at"),
    ("hackathon_teams", "created_at"),
    ("hackathons", "start_time"),
    ("hackathons", "end_time"),
    ("hackathons", "created_at"),
    ("hackathons", "updated_at"),
    ("homework_submission_fingerprints", "created_at"),
    ("homework_submissions", "submitted_at"),
    ("homework_submissions", "grading_started_at"),
    ("homeworks", "created_at"),
    ("homeworks", "updated_at"),
    ("homeworks", "archived_at"),
    ("homeworks", "grading_started_at"),
    ("import_sessions", "created_at"),
    ("import_sessions", "updated_at"),
    ("lesson_essay_questions", "created_at"),
    ("lesson_essay_questions", "updated_at"),
    ("lesson_videos", "created_at"),
    ("lesson_videos", "updated_at"),
    ("lessons", "created_at"),
    ("modules", "created_at"),
    ("questions", "created_at"),
    ("questions", "review_locked_at"),
    ("tags", "created_at"),
    ("users", "created_at"),
)


def upgrade() -> None:
    for table_name, column_name in NAIVE_ICT_COLUMNS:
        op.execute(
            f'ALTER TABLE "{table_name}" '
            f'ALTER COLUMN "{column_name}" TYPE TIMESTAMPTZ '
            f"USING \"{column_name}\" AT TIME ZONE 'Asia/Ho_Chi_Minh'"
        )


def downgrade() -> None:
    for table_name, column_name in NAIVE_ICT_COLUMNS:
        op.execute(
            f'ALTER TABLE "{table_name}" '
            f'ALTER COLUMN "{column_name}" TYPE TIMESTAMP WITHOUT TIME ZONE '
            f"USING \"{column_name}\" AT TIME ZONE 'Asia/Ho_Chi_Minh'"
        )

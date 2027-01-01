"""Persist the original request fingerprint across draft edits and approvals."""

import sqlalchemy as sa
from alembic import op

revision = "ae9047621a9d"
down_revision = "c8d1a9f4e2b0"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "import_sessions", sa.Column("payload_hash", sa.String(64), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("import_sessions", "payload_hash")

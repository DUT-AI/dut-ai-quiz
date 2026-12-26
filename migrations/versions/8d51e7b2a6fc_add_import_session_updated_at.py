"""Add the missing update timestamp for document import sessions."""

import sqlalchemy as sa
from alembic import op

revision = "8d51e7b2a6fc"
down_revision = "ccd2a6fc74bb"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "import_sessions",
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_column("import_sessions", "updated_at")

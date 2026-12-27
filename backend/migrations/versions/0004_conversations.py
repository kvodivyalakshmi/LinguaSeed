"""Store local, language-scoped teaching conversations."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "conversations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("language_id", sa.String(36), sa.ForeignKey("languages.id"), nullable=False),
        sa.Column("updated_at", sa.String(35), nullable=False),
        sa.Column("version", sa.Integer, nullable=False),
        sa.Column("state", sa.JSON, nullable=False),
    )
    op.create_index("ix_conversations_language_updated", "conversations", ["language_id", "updated_at"])


def downgrade():
    op.drop_table("conversations")

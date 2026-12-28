"""Add pack releases and portable membership without rewriting existing data."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "pack_releases",
        sa.Column("language_id", sa.String(36), sa.ForeignKey("languages.id"), primary_key=True),
        sa.Column("pack_id", sa.String(36), primary_key=True),
        sa.Column("version", sa.String(32), primary_key=True),
        sa.Column("direction", sa.String(8), primary_key=True),
        sa.Column("digest", sa.String(64), nullable=False),
        sa.Column("created_at", sa.String(35), nullable=False),
        sa.Column("trusted", sa.Boolean(), nullable=False),
    )
    op.create_table(
        "pack_members",
        sa.Column("language_id", sa.String(36), sa.ForeignKey("languages.id"), primary_key=True),
        sa.Column("pack_id", sa.String(36), primary_key=True),
        sa.Column("portable_id", sa.String(64), primary_key=True),
        sa.Column("entry_id", sa.String(36), sa.ForeignKey("knowledge_entries.id"), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
    )


def downgrade():
    op.drop_table("pack_members")
    op.drop_table("pack_releases")

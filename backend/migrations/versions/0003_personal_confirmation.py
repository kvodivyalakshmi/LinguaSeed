"""Add personal confirmation without changing existing review states."""

from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

OLD_STATES = "status IN ('draft', 'pending_review', 'approved', 'rejected', 'superseded')"
NEW_STATES = "status IN ('draft', 'pending_review', 'self_confirmed', 'approved', 'rejected', 'superseded')"


def upgrade() -> None:
    # The migration environment performs the batch copy inside an explicit SQLite
    # transaction and checks foreign keys before committing the schema change.
    with op.batch_alter_table("knowledge_revisions") as batch:
        batch.drop_constraint("ck_knowledge_review_status", type_="check")
        batch.create_check_constraint("ck_knowledge_review_status", NEW_STATES)
        batch.add_column(sa.Column("confirmed_at", sa.String(35), nullable=True))
        batch.add_column(sa.Column("superseded_from_status", sa.String(20), nullable=True))


def downgrade() -> None:
    existing = op.get_bind().execute(sa.text(
        "SELECT 1 FROM knowledge_revisions WHERE status = 'self_confirmed' "
        "OR confirmed_at IS NOT NULL OR superseded_from_status IS NOT NULL LIMIT 1"
    )).first()
    if existing:
        raise RuntimeError("Downgrade would discard confirmation history. Retain the current schema or use a backup.")
    with op.batch_alter_table("knowledge_revisions") as batch:
        batch.drop_column("superseded_from_status")
        batch.drop_column("confirmed_at")
        batch.drop_constraint("ck_knowledge_review_status", type_="check")
        batch.create_check_constraint("ck_knowledge_review_status", OLD_STATES)

"""durable Phase 1 ingestion records"""

from alembic import op
import sqlalchemy as sa

revision = "0002_ingestion_records"
down_revision = "0001_foundation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ingestion_records",
        sa.Column("kind", sa.String(length=40), nullable=False),
        sa.Column("record_id", sa.String(length=80), nullable=False),
        sa.Column("payload", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.String(length=40), nullable=False),
        sa.PrimaryKeyConstraint("kind", "record_id"),
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_table("ingestion_records")

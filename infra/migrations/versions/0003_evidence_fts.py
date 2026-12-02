"""phase 4 evidence retrieval index"""

from alembic import op
import sqlalchemy as sa

revision = "0003_evidence_fts"
down_revision = "0002_ingestion_records"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "evidence_documents",
        sa.Column("evidence_id", sa.String(length=200), primary_key=True),
        sa.Column("run_id", sa.String(length=80), nullable=False),
        sa.Column("artifact_id", sa.String(length=80), nullable=False),
        sa.Column("source_type", sa.String(length=40), nullable=False),
        sa.Column("source_label", sa.String(length=200), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("permitted", sa.Integer(), nullable=False, server_default="1"),
        if_not_exists=True,
    )
    op.execute(
        "CREATE VIRTUAL TABLE IF NOT EXISTS evidence_documents_fts USING fts5("
        "evidence_id UNINDEXED, run_id UNINDEXED, artifact_id UNINDEXED, "
        "source_type UNINDEXED, source_label, content)"
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS evidence_documents_fts")
    op.drop_table("evidence_documents")

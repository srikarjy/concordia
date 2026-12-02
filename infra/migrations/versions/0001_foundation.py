"""foundation metadata table"""
from alembic import op
import sqlalchemy as sa

revision = "0001_foundation"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("schema_meta", sa.Column("version", sa.String(length=40), primary_key=True))
    op.execute("INSERT INTO schema_meta (version) VALUES ('1.0')")


def downgrade() -> None:
    op.drop_table("schema_meta")

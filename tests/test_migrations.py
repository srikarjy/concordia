from __future__ import annotations

import sqlite3
from pathlib import Path

from alembic import command
from alembic.config import Config


def _migration_config(database: Path) -> Config:
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", f"sqlite:///{database}")
    return config


def test_migrations_upgrade_empty_database_and_repeat_without_failure(tmp_path: Path) -> None:
    database = tmp_path / "metadata.sqlite3"
    config = _migration_config(database)

    command.upgrade(config, "head")
    command.upgrade(config, "head")

    with sqlite3.connect(database) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        revision = connection.execute("SELECT version_num FROM alembic_version").fetchone()

    assert {"schema_meta", "ingestion_records", "evidence_documents", "alembic_version"} <= tables
    assert revision == ("0003_evidence_fts",)

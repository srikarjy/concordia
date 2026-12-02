from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine


class SQLiteMetadataStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.engine: Engine = create_engine(f"sqlite:///{path}", future=True)

    def initialize(self) -> None:
        with self.engine.begin() as connection:
            connection.execute(text("PRAGMA foreign_keys = ON"))
            connection.execute(text("PRAGMA journal_mode = WAL"))
            connection.execute(
                text("CREATE TABLE IF NOT EXISTS schema_meta (version TEXT PRIMARY KEY)")
            )
            connection.execute(
                text(
                    "CREATE TABLE IF NOT EXISTS ingestion_records "
                    "(kind TEXT NOT NULL, record_id TEXT NOT NULL, payload TEXT NOT NULL, "
                    "updated_at TEXT NOT NULL, PRIMARY KEY(kind, record_id))"
                )
            )

    def is_ready(self) -> bool:
        with self.engine.connect() as connection:
            return connection.execute(text("SELECT 1")).scalar_one() == 1


class SQLiteIngestionRepository:
    """Durable Phase 1 metadata and normalized-artifact reference adapter."""

    def __init__(self, path: Path, artifact_root: Path) -> None:
        from .artifacts import FilesystemArtifactStore

        self.metadata = SQLiteMetadataStore(path)
        self.metadata.initialize()
        self.artifacts = FilesystemArtifactStore(artifact_root)

    def put(self, kind: str, record_id: str, payload: dict[str, Any]) -> None:
        with self.metadata.engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO ingestion_records(kind, record_id, payload, updated_at) "
                    "VALUES (:kind, :record_id, :payload, datetime('now')) "
                    "ON CONFLICT(kind, record_id) DO UPDATE SET payload=:payload, updated_at=datetime('now')"
                ),
                {"kind": kind, "record_id": record_id, "payload": json.dumps(payload, sort_keys=True)},
            )

    def list(self, kind: str) -> list[dict[str, Any]]:
        with self.metadata.engine.connect() as connection:
            rows = connection.execute(
                text("SELECT payload FROM ingestion_records WHERE kind=:kind ORDER BY updated_at, record_id"),
                {"kind": kind},
            ).all()
        return [json.loads(row[0]) for row in rows]

    def put_artifact(self, artifact_id: str, payload: bytes) -> str:
        from uuid import UUID

        return self.artifacts.put(UUID(artifact_id), payload)

    def get_artifact(self, artifact_id: str, expected_sha256: str) -> bytes:
        from uuid import UUID

        return self.artifacts.get_verified(UUID(artifact_id), expected_sha256)

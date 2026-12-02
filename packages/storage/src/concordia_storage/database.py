from __future__ import annotations

import builtins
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
            connection.execute(
                text(
                    "CREATE TABLE IF NOT EXISTS evidence_documents "
                    "(evidence_id TEXT PRIMARY KEY, run_id TEXT NOT NULL, artifact_id TEXT NOT NULL, "
                    "source_type TEXT NOT NULL, source_label TEXT NOT NULL, content TEXT NOT NULL, "
                    "permitted INTEGER NOT NULL DEFAULT 1)"
                )
            )
            connection.execute(
                text(
                    "CREATE VIRTUAL TABLE IF NOT EXISTS evidence_documents_fts USING fts5("
                    "evidence_id UNINDEXED, run_id UNINDEXED, artifact_id UNINDEXED, "
                    "source_type UNINDEXED, source_label, content)"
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

    def index_evidence_document(
        self,
        evidence_id: str,
        run_id: str,
        artifact_id: str,
        source_type: str,
        source_label: str,
        content: str,
    ) -> None:
        with self.metadata.engine.begin() as connection:
            params = {
                "evidence_id": evidence_id,
                "run_id": run_id,
                "artifact_id": artifact_id,
                "source_type": source_type,
                "source_label": source_label,
                "content": content,
            }
            connection.execute(
                text(
                    "INSERT INTO evidence_documents "
                    "(evidence_id, run_id, artifact_id, source_type, source_label, content, permitted) "
                    "VALUES (:evidence_id, :run_id, :artifact_id, :source_type, :source_label, :content, 1) "
                    "ON CONFLICT(evidence_id) DO UPDATE SET run_id=:run_id, artifact_id=:artifact_id, "
                    "source_type=:source_type, source_label=:source_label, content=:content, permitted=1"
                ),
                params,
            )
            connection.execute(
                text("DELETE FROM evidence_documents_fts WHERE evidence_id=:evidence_id"), params
            )
            connection.execute(
                text(
                    "INSERT INTO evidence_documents_fts "
                    "(evidence_id, run_id, artifact_id, source_type, source_label, content) "
                    "VALUES (:evidence_id, :run_id, :artifact_id, :source_type, :source_label, :content)"
                ),
                params,
            )

    def search_evidence(self, query: str, limit: int = 20) -> builtins.list[dict[str, Any]]:
        bounded_limit = min(max(limit, 1), 50)
        with self.metadata.engine.connect() as connection:
            rows = connection.execute(
                text(
                    "SELECT d.evidence_id, d.run_id, d.artifact_id, d.source_type, d.source_label, "
                    "snippet(evidence_documents_fts, 5, '[', ']', '…', 18) AS excerpt "
                    "FROM evidence_documents_fts f JOIN evidence_documents d "
                    "ON d.evidence_id=f.evidence_id "
                    "WHERE evidence_documents_fts MATCH :query AND d.permitted=1 "
                    "ORDER BY rank LIMIT :limit"
                ),
                {"query": query, "limit": bounded_limit},
            ).mappings().all()
        return [dict(row) for row in rows]

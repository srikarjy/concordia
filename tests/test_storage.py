from pathlib import Path
from uuid import uuid4

import pytest
from concordia_storage import FilesystemArtifactStore, SQLiteMetadataStore


def test_artifact_store_round_trip_and_digest(tmp_path: Path) -> None:
    store = FilesystemArtifactStore(tmp_path / "artifacts")
    artifact_id = uuid4()
    payload = b"synthetic fixture"
    digest = store.put(artifact_id, payload)
    assert len(digest) == 64
    assert store.get(artifact_id) == payload
    assert store.get_verified(artifact_id, digest) == payload


def test_artifact_store_rejects_silent_overwrite(tmp_path: Path) -> None:
    store = FilesystemArtifactStore(tmp_path / "artifacts")
    artifact_id = uuid4()
    store.put(artifact_id, b"first")
    with pytest.raises(FileExistsError):
        store.put(artifact_id, b"different")


def test_sqlite_metadata_store_initializes(tmp_path: Path) -> None:
    store = SQLiteMetadataStore(tmp_path / "metadata.sqlite3")
    store.initialize()
    assert store.is_ready()

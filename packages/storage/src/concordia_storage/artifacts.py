from __future__ import annotations

import hashlib
import os
from pathlib import Path
from uuid import UUID


class FilesystemArtifactStore:
    """Managed artifact storage; callers provide IDs, never filesystem paths."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def put(self, artifact_id: UUID, payload: bytes) -> str:
        digest = hashlib.sha256(payload).hexdigest()
        destination = (self.root / f"{artifact_id}.bin").resolve()
        if destination.parent != self.root:
            raise ValueError("artifact path escaped managed root")
        if destination.exists():
            existing = destination.read_bytes()
            if existing != payload:
                raise FileExistsError("immutable artifact cannot be overwritten")
            return digest
        temporary = self.root / f".{artifact_id}.tmp"
        temporary.write_bytes(payload)
        os.replace(temporary, destination)
        return digest

    def get(self, artifact_id: UUID) -> bytes:
        destination = (self.root / f"{artifact_id}.bin").resolve()
        if destination.parent != self.root:
            raise ValueError("artifact path escaped managed root")
        return destination.read_bytes()

    def get_verified(self, artifact_id: UUID, expected_sha256: str) -> bytes:
        payload = self.get(artifact_id)
        observed = hashlib.sha256(payload).hexdigest()
        if observed != expected_sha256:
            raise ValueError("artifact digest mismatch")
        return payload

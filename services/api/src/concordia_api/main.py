from __future__ import annotations

import os
from pathlib import Path

from concordia_core import FakeWorker
from concordia_storage import SQLiteMetadataStore
from fastapi import FastAPI

_data_root = Path(os.environ.get("CONCORDIA_DATA_ROOT", ".concordia"))
_metadata = SQLiteMetadataStore(_data_root / "metadata.sqlite3")
_worker = FakeWorker()
app = FastAPI(title="Concordia API", version="0.1.0")


@app.on_event("startup")
def initialize() -> None:
    _metadata.initialize()


@app.get("/health/live")
def live() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/ready")
def ready() -> dict[str, str]:
    if not _metadata.is_ready():
        raise RuntimeError("metadata store is not ready")
    return {"status": "ready", "worker": _worker.health()}


@app.get("/api/v1/capabilities")
def capabilities() -> dict[str, object]:
    return {
        "schema_version": "1.0",
        "status": "foundation",
        "data_categories": [
            "synthetic_multiomics",
            "public_derived_multiomics",
            "deidentified_derived_multiomics",
        ],
        "operations": [],
        "llm_runtime": False,
    }

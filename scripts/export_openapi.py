"""Export the real FastAPI schema for the scientist workbench client."""
# ruff: noqa: E402, I001

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for relative in (
    "packages/contracts/src",
    "packages/core/src",
    "packages/storage/src",
    "services/api/src",
):
    sys.path.insert(0, str(ROOT / relative))

from concordia_api.main import app  # noqa: E402


schema = json.dumps(app.openapi(), indent=2, sort_keys=True) + "\n"
if len(sys.argv) > 1:
    Path(sys.argv[1]).write_text(schema, encoding="utf-8")
else:
    print(schema, end="")

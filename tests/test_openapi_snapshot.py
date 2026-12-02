import json
from pathlib import Path

from concordia_api.main import app


def test_openapi_phase0_snapshot_routes_match() -> None:
    snapshot = json.loads((Path(__file__).parent / "fixtures" / "openapi.json").read_text())
    generated = app.openapi()
    assert generated["info"]["title"] == snapshot["info"]["title"]
    assert generated["info"]["version"] == snapshot["info"]["version"]
    assert set(generated["paths"]) == set(snapshot["paths"])

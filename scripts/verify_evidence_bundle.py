from __future__ import annotations

import argparse
import json
from pathlib import Path

from concordia_core.evidence import verify_evidence_bundle_file


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify a Concordia evidence bundle offline.")
    parser.add_argument("bundle", type=Path, help="Path to the exported evidence bundle JSON")
    parser.add_argument(
        "--artifact-root",
        type=Path,
        default=None,
        help="Optional managed artifact directory; verifies every referenced artifact hash",
    )
    args = parser.parse_args()
    result = verify_evidence_bundle_file(args.bundle, args.artifact_root)
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

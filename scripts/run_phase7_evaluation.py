"""Run the frozen Phase 7 synthetic evaluation without changing backend methods."""

from __future__ import annotations

import copy
import hashlib
import json
import platform
import resource
import sys
import time
from pathlib import Path
from typing import Any

from concordia_contracts import DataCategory, ModalitySpec
from concordia_core import ConcordiaWorkflow

PROTOCOL = Path("Concordia_Design/evaluation/phase7-protocol.json")
FIXTURE = Path("tests/fixtures/phase6_synthetic.csv")
OUTPUT = Path("Concordia_Design/evaluation/results/phase7-synthetic.json")
FIGURE = Path("Concordia_Design/evaluation/results/phase7-synthetic-accuracy.svg")


def _peak_memory_kb() -> int:
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(value / 1024) if sys.platform == "darwin" else int(value)


def _mask(rows: list[dict[str, Any]], modalities: tuple[str, ...]) -> list[dict[str, Any]]:
    result = copy.deepcopy(rows)
    for row in result:
        for modality in modalities:
            row["modalities"][modality] = [None]
            row["availability"][modality] = False
            row["missingness_mask"][modality] = 1
    return result


def main() -> None:
    protocol_bytes = PROTOCOL.read_bytes()
    workflow = ConcordiaWorkflow()
    project = workflow.create_project("Phase 7 synthetic evaluation", "Frozen engineering validation", DataCategory.SYNTHETIC_MULTIOMICS)
    modalities = [
        ModalitySpec(modality_id="rna", display_label="RNA", feature_namespace="gene", source_ref="phase6-fixture", unit_policy="normalized", allowed_missingness="explicit_mask"),
        ModalitySpec(modality_id="protein", display_label="Protein", feature_namespace="protein", source_ref="phase6-fixture", unit_policy="normalized", allowed_missingness="explicit_mask"),
    ]
    manifest, quality = workflow.register_dataset(project.project_id, FIXTURE.name, FIXTURE.read_bytes(), "phase6-fixture", "test-only", modalities)
    if not quality.eligible:
        raise RuntimeError(f"fixture is not eligible: {quality.blocked_reasons}")
    rows = workflow.datasets[manifest.dataset_id].rows
    seeds = [17, 23, 31, 47, 59]
    conditions = {
        "observed": rows,
        "simulated_protein_missing": _mask(rows, ("protein",)),
        "simulated_rna_missing": _mask(rows, ("rna",)),
        "simulated_both_missing": _mask(rows, ("rna", "protein")),
    }
    records: list[dict[str, Any]] = []
    for condition, condition_rows in conditions.items():
        for seed in seeds:
            for method, declared_modalities in (
                ("modality_adaptive_gated_linear_v1", ("rna", "protein")),
                ("complete_modality_logistic_v1", ("rna", "protein")),
                ("single_modality_rna_exploratory", ("rna",)),
            ):
                operation = "modality_adaptive_gated_linear_v1" if method == "single_modality_rna_exploratory" else method
                started = time.perf_counter()
                try:
                    result = workflow._execute_registered_method(condition_rows, declared_modalities, operation, {"seed": seed})
                    status = "measured"
                    error = None
                except Exception as exc:
                    result = {}
                    status = "inconclusive"
                    error = f"{type(exc).__name__}: {exc}"
                records.append({"condition": condition, "seed": seed, "method": method, "modalities": list(declared_modalities), "status": status, "error": error, "runtime_ms": round((time.perf_counter() - started) * 1000, 3), "peak_process_memory_kb": _peak_memory_kb(), "result": result})
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    payload = {"protocol_id": json.loads(protocol_bytes)["protocol_id"], "protocol_sha256": hashlib.sha256(protocol_bytes).hexdigest(), "fixture_sha256": hashlib.sha256(FIXTURE.read_bytes()).hexdigest(), "python": sys.version, "platform": platform.platform(), "records": records, "memory_measurement": "process-level ru_maxrss; not an isolated method allocation", "limitations": ["Synthetic six-row fixture only.", "No real-data biological validation.", "Per-seed values are descriptive and not inferential."]}
    OUTPUT.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    summary: dict[tuple[str, str], list[float]] = {}
    for record in records:
        metric = record["result"].get("proposed") or {}
        if metric.get("accuracy") is not None:
            summary.setdefault((record["condition"], record["method"]), []).append(float(metric["accuracy"]))
    width, height = 920, 360
    bars = []
    for index, ((condition, _method), values) in enumerate(sorted(summary.items())):
        x = 30 + index * 95
        bar_height = int(sum(values) / len(values) * 220)
        bars.append(f'<rect x="{x}" y="{290 - bar_height}" width="58" height="{bar_height}" fill="#0f766e"/><text x="{x + 29}" y="310" text-anchor="middle" font-size="10" transform="rotate(45 {x + 29} 310)">{condition.replace("simulated_", "")[:13]}</text><text x="{x + 29}" y="{280 - bar_height}" text-anchor="middle" font-size="10">{sum(values) / len(values):.2f}</text>')
    FIGURE.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><title>Mean held-out accuracy across five seeds</title><desc>Descriptive synthetic engineering evaluation; not biological validation.</desc><rect width="100%" height="100%" fill="white"/><text x="30" y="28" font-family="sans-serif" font-size="18">Mean held-out accuracy by condition and method</text><text x="30" y="50" font-family="sans-serif" font-size="12" fill="#555">Five fixed seeds; six-row synthetic fixture; bars are descriptive only.</text><line x1="30" y1="290" x2="890" y2="290" stroke="#333"/>{"".join(bars)}<text x="30" y="345" font-family="sans-serif" font-size="11" fill="#555">Accuracy (0–1); method identity is encoded in the underlying JSON manifest.</text></svg>')
    print(json.dumps({"output": str(OUTPUT), "figure": str(FIGURE), "protocol_sha256": payload["protocol_sha256"], "fixture_sha256": payload["fixture_sha256"], "records": len(records)}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

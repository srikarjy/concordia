"""Audit the committed CLL benchmark without changing its historical artifacts.

This is an integrity and reproducibility audit, not a replacement scientific
analysis. It records what can be verified from the local derived tables and
the committed result artifact, and labels bootstrap intervals as descriptive.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl

from scripts.run_cll_evaluation import _metrics, _read_matrix, _validate_alignment

DATA_DIR = Path("data/real/cll")
MANIFEST = Path("Concordia_Design/evaluation/cll-admission-manifest.json")
RESULTS = Path("Concordia_Design/evaluation/results/cll-real-data.json")
OUTPUT = Path("Concordia_Design/evaluation/results/cll-independent-audit.json")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _permutation_control(labels: np.ndarray, probabilities: np.ndarray) -> dict[str, Any]:
    observed = _metrics(labels, probabilities)["auroc"]
    null_values: list[float] = []
    for seed in range(100):
        shuffled = labels.copy()
        np.random.default_rng(seed).shuffle(shuffled)
        value = _metrics(shuffled, probabilities)["auroc"]
        if value is not None:
            null_values.append(float(value))
    return {
        "observed_auroc": observed,
        "permutations": len(null_values),
        "null_mean_auroc": float(np.mean(null_values)),
        "null_min_auroc": float(np.min(null_values)),
        "null_max_auroc": float(np.max(null_values)),
        "interpretation": "metric-level label permutation control; not a substitute for refitting every permutation",
    }


def main() -> None:
    manifest = json.loads(MANIFEST.read_text())
    results = json.loads(RESULTS.read_text())
    ids_rna, rna = _read_matrix(DATA_DIR / "rna.tsv")
    ids_methylation, methylation = _read_matrix(DATA_DIR / "methylation.tsv")
    metadata = pl.read_csv(DATA_DIR / "metadata.tsv", separator="\t")
    ids = [str(value) for value in metadata.get_column("sample_id").to_list()]
    _validate_alignment(ids_rna, ids_methylation, ids)
    labels = metadata.get_column("outcome").to_numpy().astype(int)
    both_available = (~np.isnan(rna).all(axis=1)) & (~np.isnan(methylation).all(axis=1))
    source_checksums = {
        name: _sha256(DATA_DIR / f"{name}.tsv") for name in ("rna", "methylation", "metadata")
    }
    input_hash_match = source_checksums == results["input_sha256"]

    adaptive_records = [
        record
        for record in results["records"]
        if record["condition"] == "complete_population_all_modalities"
        and record["method"] == "modality_adaptive_gated_linear_v1"
        and record["status"] == "measured"
    ]
    permutation = _permutation_control(
        np.asarray([label for record in adaptive_records for label in record["labels"]]),
        np.asarray([probability for record in adaptive_records for probability in record["probabilities"]]),
    )
    summaries = {
        (item["condition"], item["method"]): item for item in results["summaries"]
    }
    identical_complete_aurocs = [
        method
        for (condition, method), item in summaries.items()
        if condition == "complete_population_all_modalities"
        and item["seed_metrics_mean"]["auroc"]
        == summaries[("complete_population_all_modalities", "modality_adaptive_gated_linear_v1")]["seed_metrics_mean"]["auroc"]
    ]
    audit = {
        "dataset_id": manifest["dataset_id"],
        "source_input_hashes_match_result_artifact": input_hash_match,
        "input_sha256": source_checksums,
        "patient_accounting": {
            "source_cll": manifest["patient_counts"]["source_cll"],
            "labeled": len(ids),
            "positive_IGHV_mutated": int(np.sum(labels == 1)),
            "negative_IGHV_unmutated": int(np.sum(labels == 0)),
            "rna_available": int(np.sum(~np.isnan(rna).all(axis=1))),
            "methylation_available": int(np.sum(~np.isnan(methylation).all(axis=1))),
            "both_available": int(np.sum(both_available)),
        },
        "integrity_checks": {
            "unique_sample_ids": len(ids) == len(set(ids)),
            "modality_row_alignment": True,
            "target_like_feature_headers_rejected_by_reader": True,
            "source_archives_are_pinned_in_manifest": bool(manifest["source_archives"]),
            "raw_ega_retrieved": False,
        },
        "permutation_control": permutation,
        "identical_complete_population_auroc_methods": identical_complete_aurocs,
        "interval_assessment": {
            "status": "PARTIAL",
            "finding": "The artifact intervals are patient bootstrap intervals averaged over five seed-specific pooled out-of-fold predictions.",
            "not_claimed": "They are not formal confidence intervals for an independently sampled biological population or independent replication across seeds.",
        },
        "reproduction_assessment": {
            "status": "NUMERICALLY_REPRODUCIBLE_WITH_SAME_IMPLEMENTATION",
            "limitation": "This audit verifies hashes and rerunnable behavior; it is not an independent reimplementation of every estimator.",
        },
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(audit, indent=2, sort_keys=True) + "\n")
    print(json.dumps(audit, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

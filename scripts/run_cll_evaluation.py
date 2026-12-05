"""Run the frozen, CPU-only CLL IGHV benchmark on locally retrieved matrices."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import re
import resource
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl

DATA_DIR = Path(os.environ.get("CONCORDIA_CLL_DATA_DIR", "data/real/cll"))
PROTOCOL = Path("Concordia_Design/evaluation/cll-protocol.json")
MANIFEST = Path("Concordia_Design/evaluation/cll-admission-manifest.json")
OUTPUT = Path(os.environ.get("CONCORDIA_CLL_OUTPUT", "Concordia_Design/evaluation/results/cll-real-data.json"))
FIGURE = Path(os.environ.get("CONCORDIA_CLL_FIGURE", "Concordia_Design/evaluation/results/cll-real-data-auroc.svg"))
SEEDS = (17, 23, 31, 47, 59)
TOP_K = 64
_TARGET_LIKE_FEATURE = re.compile(r"(?:^|[_-])(ighv|outcome|label|target|status)(?:$|[_-])", re.IGNORECASE)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _peak_memory_kb() -> int:
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(value / 1024) if sys.platform == "darwin" else int(value)


def _read_matrix(path: Path) -> tuple[list[str], np.ndarray]:
    table = pl.read_csv(path, separator="\t", null_values=[""])
    if "sample_id" not in table.columns:
        raise ValueError(f"{path} is missing the sample_id column")
    feature_names = [name for name in table.columns if name != "sample_id"]
    target_like = [name for name in feature_names if _TARGET_LIKE_FEATURE.search(name)]
    if target_like:
        raise ValueError(f"{path} contains target-like feature columns: {target_like}")
    ids = table.get_column("sample_id").to_list()
    if len(ids) != len(set(ids)):
        raise ValueError(f"{path} contains duplicate sample IDs")
    values = table.drop("sample_id").cast(pl.Float64).to_numpy()
    return [str(item) for item in ids], values


def _validate_alignment(*id_sets: list[str]) -> None:
    if not id_sets or any(len(ids) != len(set(ids)) for ids in id_sets):
        raise ValueError("sample IDs must be unique in every input")
    first = id_sets[0]
    if any(ids != first for ids in id_sets[1:]):
        raise ValueError("sample IDs are not aligned across real-data inputs")


def _assert_disjoint_ids(train_ids: list[str], test_ids: list[str]) -> None:
    overlap = set(train_ids).intersection(test_ids)
    if overlap:
        raise ValueError(f"training/test patient overlap detected: {sorted(overlap)[:5]}")


def _stratified_folds(y: np.ndarray, seed: int, n_folds: int = 5) -> list[tuple[np.ndarray, np.ndarray]]:
    rng = np.random.default_rng(seed)
    assignments = np.full(len(y), -1, dtype=int)
    for label in (0, 1):
        indices = np.flatnonzero(y == label)
        rng.shuffle(indices)
        for offset, index in enumerate(indices):
            assignments[index] = offset % n_folds
    return [(np.flatnonzero(assignments != fold), np.flatnonzero(assignments == fold)) for fold in range(n_folds)]


def _fold_features(train: np.ndarray, test: np.ndarray, top_k: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    available = ~np.isnan(train).all(axis=1)
    if not available.any():
        return np.zeros((len(train), 1)), np.zeros((len(test), 1)), np.zeros(len(train)), np.zeros(len(test))
    train_available = train[available]
    means = np.nanmean(train_available, axis=0)
    means = np.nan_to_num(means, nan=0.0)
    variances = np.nanvar(train_available, axis=0)
    order = np.argsort(np.nan_to_num(variances, nan=-1.0))[::-1]
    selected = order[: min(top_k, train.shape[1])]
    selected_means = means[selected]
    selected_std = np.nanstd(train_available[:, selected], axis=0)
    selected_std = np.where(np.isfinite(selected_std) & (selected_std > 1e-12), selected_std, 1.0)

    def transform(matrix: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        present = ~np.isnan(matrix).all(axis=1)
        values = np.nan_to_num(matrix[:, selected], nan=selected_means)
        z = (values - selected_means) / selected_std
        score = np.mean(z, axis=1, keepdims=True)
        score[~present] = 0.0
        return score, present.astype(float)

    train_score, train_mask = transform(train)
    test_score, test_mask = transform(test)
    return train_score, test_score, train_mask, test_mask


def _fit_logistic(x: np.ndarray, y: np.ndarray, l2: float = 1.0) -> np.ndarray:
    design = np.column_stack([np.ones(len(x)), x])
    weights = np.zeros(design.shape[1])
    for _ in range(1000):
        probabilities = 1.0 / (1.0 + np.exp(-np.clip(design @ weights, -30.0, 30.0)))
        gradient = (design.T @ (probabilities - y)) / len(y)
        gradient[1:] += l2 * weights[1:]
        step = 0.25 / (1.0 + np.linalg.norm(gradient))
        next_weights = weights - step * gradient
        if np.linalg.norm(next_weights - weights) < 1e-8:
            weights = next_weights
            break
        weights = next_weights
    return weights


def _predict(weights: np.ndarray, x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-np.clip(np.column_stack([np.ones(len(x)), x]) @ weights, -30.0, 30.0)))


def _auroc(y: np.ndarray, p: np.ndarray) -> float | None:
    positives = int(np.sum(y == 1))
    negatives = int(np.sum(y == 0))
    if positives == 0 or negatives == 0:
        return None
    order = np.argsort(p, kind="mergesort")
    sorted_p = p[order]
    ranks = np.empty(len(p), dtype=float)
    start = 0
    while start < len(p):
        end = start + 1
        while end < len(p) and sorted_p[end] == sorted_p[start]:
            end += 1
        ranks[order[start:end]] = (start + 1 + end) / 2
        start = end
    return float((np.sum(ranks[y == 1]) - positives * (positives + 1) / 2) / (positives * negatives))


def _metrics(y: np.ndarray, p: np.ndarray) -> dict[str, float | int | None]:
    predictions = (p >= 0.5).astype(int)
    balanced = []
    for label in (0, 1):
        present = y == label
        balanced.append(float(np.mean(predictions[present] == label)) if present.any() else float("nan"))
    bins = np.linspace(0.0, 1.0, 11)
    ece = 0.0
    for lower, upper in zip(bins[:-1], bins[1:], strict=True):
        selected = (p >= lower) & ((p < upper) if upper < 1 else (p <= upper))
        if selected.any():
            ece += float(np.sum(selected) / len(p)) * abs(float(np.mean(p[selected])) - float(np.mean(y[selected])))
    return {
        "n": int(len(y)),
        "positive": int(np.sum(y == 1)),
        "negative": int(np.sum(y == 0)),
        "auroc": _auroc(y, p),
        "balanced_accuracy": float(np.nanmean(balanced)),
        "brier": float(np.mean((p - y) ** 2)),
        "ece_10_bins": ece,
    }


def _bootstrap_ci(y: np.ndarray, p: np.ndarray, seed: int, metric: str) -> list[float] | None:
    if len(y) < 20 or _auroc(y, p) is None:
        return None
    rng = np.random.default_rng(seed)
    values: list[float] = []
    for _ in range(1000):
        indices = rng.integers(0, len(y), len(y))
        result = _metrics(y[indices], p[indices])[metric]
        if result is not None and np.isfinite(float(result)):
            values.append(float(result))
    return [float(np.quantile(values, 0.025)), float(np.quantile(values, 0.975))] if values else None


def _evaluate_condition(
    rna: np.ndarray,
    methylation: np.ndarray,
    y: np.ndarray,
    seed: int,
    condition: str,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for train_indices, test_indices in _stratified_folds(y, seed):
        train_rna, test_rna = rna[train_indices], rna[test_indices]
        train_methylation, test_methylation = methylation[train_indices], methylation[test_indices]
        rna_train, rna_test, rna_train_mask, rna_test_mask = _fold_features(train_rna, test_rna, TOP_K)
        meth_train, meth_test, meth_train_mask, meth_test_mask = _fold_features(train_methylation, test_methylation, TOP_K)
        majority = np.full(len(test_indices), np.mean(y[train_indices]))
        rows.append({"condition": condition, "seed": seed, "method": "majority_class_v1", "status": "measured", "n_train": int(len(train_indices)), "n_test": int(len(test_indices)), "runtime_ms": 0.0, "peak_process_memory_kb": _peak_memory_kb(), "metrics": _metrics(y[test_indices], majority), "probabilities": majority.tolist(), "labels": y[test_indices].astype(int).tolist()})
        x = {
            "rna_only_logistic_v1": (rna_train, rna_test, rna_train_mask, rna_test_mask, True),
            "methylation_only_logistic_v1": (meth_train, meth_test, meth_train_mask, meth_test_mask, True),
            "concatenated_logistic_v1": (np.column_stack([rna_train, meth_train]), np.column_stack([rna_test, meth_test]), rna_train_mask * meth_train_mask, rna_test_mask * meth_test_mask, True),
            "complete_case_logistic_v1": (np.column_stack([rna_train, meth_train]), np.column_stack([rna_test, meth_test]), rna_train_mask * meth_train_mask, rna_test_mask * meth_test_mask, True),
            "concatenated_mask_indicators_v1": (np.column_stack([rna_train, meth_train, rna_train_mask, meth_train_mask]), np.column_stack([rna_test, meth_test, rna_test_mask, meth_test_mask]), np.ones(len(train_indices)), np.ones(len(test_indices)), False),
            "modality_adaptive_gated_linear_v1": (np.column_stack([rna_train, meth_train, rna_train_mask, meth_train_mask]), np.column_stack([rna_test, meth_test, rna_test_mask, meth_test_mask]), np.ones(len(train_indices)), np.ones(len(test_indices)), False),
        }
        for method, (x_train, x_test, train_mask, test_mask, requires_complete) in x.items():
            if requires_complete and (not np.all(train_mask) or not np.all(test_mask)):
                rows.append({"condition": condition, "seed": seed, "method": method, "status": "not_estimable", "n_train": int(len(train_indices)), "n_test": int(len(test_indices)), "reason": "required modality unavailable in a fold"})
                continue
            started = time.perf_counter()
            weights = _fit_logistic(x_train, y[train_indices])
            probabilities = _predict(weights, x_test)
            rows.append({"condition": condition, "seed": seed, "method": method, "status": "measured", "n_train": int(len(train_indices)), "n_test": int(len(test_indices)), "runtime_ms": round((time.perf_counter() - started) * 1000, 3), "peak_process_memory_kb": _peak_memory_kb(), "metrics": _metrics(y[test_indices], probabilities), "probabilities": probabilities.tolist(), "labels": y[test_indices].astype(int).tolist()})
    return rows


def main() -> None:
    if not (DATA_DIR / "metadata.tsv").exists():
        raise SystemExit("Run: Rscript scripts/fetch_cll_dataset.R data/real/cll")
    ids_rna, rna = _read_matrix(DATA_DIR / "rna.tsv")
    ids_methylation, methylation = _read_matrix(DATA_DIR / "methylation.tsv")
    metadata = pl.read_csv(DATA_DIR / "metadata.tsv", separator="\t")
    ids = metadata.get_column("sample_id").to_list()
    _validate_alignment(ids_rna, ids_methylation, ids)
    y = metadata.get_column("outcome").to_numpy().astype(int)
    both_available = (~np.isnan(rna).all(axis=1)) & (~np.isnan(methylation).all(axis=1))
    conditions = {
        "natural_missingness": (rna, methylation, np.ones(len(y), dtype=bool)),
        "complete_population_all_modalities": (rna, methylation, both_available),
        "simulated_rna_missing": (np.full_like(rna, np.nan), methylation, both_available),
        "simulated_methylation_missing": (rna, np.full_like(methylation, np.nan), both_available),
        "simulated_both_missing": (np.full_like(rna, np.nan), np.full_like(methylation, np.nan), both_available),
    }
    records: list[dict[str, Any]] = []
    for condition, (condition_rna, condition_methylation, population) in conditions.items():
        for seed in SEEDS:
            records.extend(_evaluate_condition(condition_rna[population], condition_methylation[population], y[population], seed, condition))
    payload = {
        "dataset_id": json.loads(MANIFEST.read_text())["dataset_id"],
        "protocol_sha256": _sha256(PROTOCOL),
        "admission_manifest_sha256": _sha256(MANIFEST),
        "input_sha256": {name: _sha256(DATA_DIR / f"{name}.tsv") for name in ("rna", "methylation", "metadata")},
        "python": sys.version,
        "platform": platform.platform(),
        "top_k_features_per_modality": TOP_K,
        "records": records,
        "summaries": [],
        "limitations": ["No biological replication is implied by repeated folds or seeds.", "Bootstrap intervals are descriptive patient-resampling intervals.", "The adaptive method is the registered mask-aware linear implementation, not a new architecture."],
    }
    grouped: dict[tuple[str, str, int], tuple[list[int], list[float]]] = {}
    for record in records:
        if record["status"] != "measured":
            continue
        key = (str(record["condition"]), str(record["method"]), int(record["seed"]))
        labels, probabilities = grouped.setdefault(key, ([], []))
        labels.extend(record["labels"])
        probabilities.extend(record["probabilities"])
    by_method: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for (condition, method, seed), (labels, probabilities) in sorted(grouped.items()):
        label_array = np.asarray(labels, dtype=int)
        probability_array = np.asarray(probabilities, dtype=float)
        by_method.setdefault((condition, method), []).append({"seed": seed, "metrics": _metrics(label_array, probability_array), "bootstrap": {metric: _bootstrap_ci(label_array, probability_array, 101 + seed, metric) for metric in ("auroc", "balanced_accuracy", "brier", "ece_10_bins")}})
    for (condition, method), seed_results in sorted(by_method.items()):
        metric_names = ("auroc", "balanced_accuracy", "brier", "ece_10_bins")
        means = {metric: float(np.mean([float(item["metrics"][metric]) for item in seed_results if item["metrics"][metric] is not None])) for metric in metric_names}
        ranges = {metric: [float(min(float(item["metrics"][metric]) for item in seed_results if item["metrics"][metric] is not None)), float(max(float(item["metrics"][metric]) for item in seed_results if item["metrics"][metric] is not None))] for metric in metric_names}
        cis = {metric: ([float(np.mean([item["bootstrap"][metric][0] for item in seed_results if item["bootstrap"][metric] is not None])), float(np.mean([item["bootstrap"][metric][1] for item in seed_results if item["bootstrap"][metric] is not None]))] if any(item["bootstrap"][metric] is not None for item in seed_results) else None) for metric in metric_names}
        payload["summaries"].append({"condition": condition, "method": method, "n_evaluation_units": int(seed_results[0]["metrics"]["n"]), "seed_metrics_mean": means, "seed_metrics_range": ranges, "bootstrap_95ci_mean_of_seed_intervals": cis, "seed_results": seed_results})
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
    summary: dict[str, list[float]] = {}
    for record in records:
        if record["status"] == "measured":
            metric = record["metrics"]["auroc"]
            if metric is not None:
                summary.setdefault(f'{record["condition"]}:{record["method"]}', []).append(metric)  # type: ignore[union-attr]
    bars = []
    for index, (label, values) in enumerate(sorted(summary.items())):
        mean = float(np.mean(values))
        x = 30 + index * 100
        height = int(mean * 220)
        bars.append(f'<rect x="{x}" y="{290-height}" width="60" height="{height}" fill="#0f766e"/><text x="{x+30}" y="310" text-anchor="middle" font-size="9" transform="rotate(45 {x+30} 310)">{label[:15]}</text><text x="{x+30}" y="{280-height}" text-anchor="middle" font-size="10">{mean:.2f}</text>')
    FIGURE.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="360" viewBox="0 0 1200 360"><title>CLL held-out AUROC by condition</title><desc>Measured patient-level cross-validation summary; not a claim of superiority.</desc><rect width="100%" height="100%" fill="white"/><text x="30" y="28" font-family="sans-serif" font-size="18">CLL IGHV benchmark: mean held-out AUROC</text><text x="30" y="50" font-family="sans-serif" font-size="12" fill="#555">Five stratified seeds; fold-local feature selection and normalization; descriptive only.</text><line x1="30" y1="290" x2="1160" y2="290" stroke="#333"/>{"".join(bars)}<text x="30" y="345" font-family="sans-serif" font-size="11" fill="#555">AUROC; complete-case and unavailable methods are omitted from this chart.</text></svg>')
    print(json.dumps({"output": str(OUTPUT), "figure": str(FIGURE), "records": len(records), "protocol_sha256": payload["protocol_sha256"]}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

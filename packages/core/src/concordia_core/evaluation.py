from __future__ import annotations

import json
import os
import resource
import time
from typing import Any, Literal, cast
from uuid import UUID

from concordia_contracts import EvaluationResult

from .credibility import CHECK_IDS, evaluation_digest, run_credibility_checks

PROTOCOL_ID = "concordia-credibility-v1"
PROTOCOL_VERSION = "1"


def _valid_case(case_id: str) -> dict[str, Any]:
    run_id = UUID(case_id)
    input_hash = "a" * 64
    plan_hash = "b" * 64
    rows = [
        {"sample_id": f"s{i}", "cohort": cohort, "outcome": i % 2,
         "unit": "outcome_units", "availability": {"rna": True, "protein": i != 5}}
        for i, cohort in enumerate(("a", "a", "b", "b", "c", "c"))
    ]
    result = {
        "method": "modality_adaptive_gated_linear_v1",
        "input_sha256": input_hash,
        "n_rows": {"train": 2, "calibration": 2, "test": 2},
        "split": {"train_cohorts": ["a"], "calibration_cohorts": ["b"], "test_cohorts": ["c"]},
        "missing_modality": {"rna": {"n_missing": 0}, "protein": {"n_missing": 1}},
        "predictions": [{"sample_id": "s4"}, {"sample_id": "s5"}],
        "result_rows": [{"unit": "probability"}],
    }
    result_bytes = json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
    return {
        "case_id": case_id,
        "run_id": str(run_id),
        "dataset_manifest": {
            "dataset_id": "dataset-1", "source_label": "frozen fixture", "license": "CC0",
            "normalized_sha256": input_hash,
            "modalities": [
                {"modality_id": "rna", "source_ref": "fixture", "unit_policy": "normalized"},
                {"modality_id": "protein", "source_ref": "fixture", "unit_policy": "normalized"},
            ],
        },
        "quality": {"quality_report_id": "quality-1", "eligible": True, "warnings": []},
        "rows": rows,
        "plan": {"plan_id": "plan-1", "plan_hash": plan_hash},
        "result": result,
        "manifest": {
            "run_id": str(run_id), "plan_id": "plan-1", "dataset_id": "dataset-1",
            "input_artifact_id": "artifact-1", "input_sha256": input_hash,
            "plan_hash": plan_hash, "method_id": result["method"], "method_version": "1",
            "source_commit": "0123456789abcdef", "lock_digest": "c" * 64,
            "result_artifact_id": "result-1",
            "result_sha256": evaluation_digest(result),
        },
        "result_bytes": result_bytes.decode(),
        "expected_block": False,
        "baseline_rules": set(),
    }


def frozen_cases(fixture_set: str) -> list[dict[str, Any]]:
    ids = {
        "development": [
            ("dev-valid", "00000000-0000-0000-0000-000000000001"),
            ("dev-missingness-hidden", "00000000-0000-0000-0000-000000000002"),
            ("dev-split-overlap", "00000000-0000-0000-0000-000000000003"),
            ("dev-metadata-missing", "00000000-0000-0000-0000-000000000004"),
            ("dev-denominator-mismatch", "00000000-0000-0000-0000-000000000005"),
            ("dev-result-hash", "00000000-0000-0000-0000-000000000006"),
        ],
        "held_out": [
            ("heldout-valid", "00000000-0000-0000-0000-000000000101"),
            ("heldout-unsupported-conclusion", "00000000-0000-0000-0000-000000000102"),
            ("heldout-unit-inconsistency", "00000000-0000-0000-0000-000000000103"),
            ("heldout-rule-unavailable", "00000000-0000-0000-0000-000000000104"),
        ],
    }
    cases = [_valid_case(case_id) for _label, case_id in ids[fixture_set]]
    for case, (label, _case_id) in zip(cases, ids[fixture_set], strict=True):
        case["case_id"] = label
    if fixture_set == "development":
        faults: tuple[str, ...] = ("missingness", "split", "metadata", "denominator", "hash")
    else:
        faults = ("conclusion", "units", "rules")
    for case, fault in zip(cases[1:], faults, strict=True):
        case["expected_block"] = True
        if fault == "missingness":
            case["result"]["missing_modality"] = {}
            case["baseline_rules"] = {"missingness"}
        elif fault == "split":
            case["result"]["split"]["test_cohorts"] = ["b"]
            case["baseline_rules"] = {"split"}
        elif fault == "metadata":
            case["dataset_manifest"]["license"] = ""
            case["baseline_rules"] = {"metadata"}
        elif fault == "denominator":
            case["result"]["n_rows"]["test"] = 4
            case["baseline_rules"] = {"denominator"}
        elif fault == "hash":
            case["manifest"]["result_sha256"] = "d" * 64
            case["baseline_rules"] = {"hash"}
        elif fault == "conclusion":
            case["result"]["conclusion"] = "This proves a causal clinical benefit."
        elif fault == "units":
            case["rows"][0]["unit"] = "other_units"
        elif fault == "rules":
            case["available_rules"] = list(CHECK_IDS[:-1])
    return cases


def run_frozen_evaluation(fixture_set: str) -> dict[str, Any]:
    if fixture_set not in {"development", "held_out"}:
        raise ValueError("fixture_set must be development or held_out")
    started = time.perf_counter()
    cases = frozen_cases(fixture_set)
    expected = detected = false_positives = missed = 0
    details: list[dict[str, Any]] = []
    for case in cases:
        findings = run_credibility_checks(
            run_id=UUID(case["run_id"]),
            dataset_manifest=case["dataset_manifest"], quality=case["quality"], rows=case["rows"],
            plan=case["plan"], result=case["result"], manifest=case["manifest"],
            result_bytes=case["result_bytes"].encode(),
            available_rules=set(case["available_rules"]) if "available_rules" in case else None,
        )
        actual = any(item["severity"] == "block" for item in findings)
        expected += int(case["expected_block"])
        detected += int(actual)
        false_positives += int(actual and not case["expected_block"])
        missed += int(case["expected_block"] and not actual)
        details.append({"case_id": case["case_id"], "expected_block": case["expected_block"], "detected_block": actual})
    precision = detected / max(1, detected + false_positives)
    recall = (detected - false_positives) / max(1, expected)
    result = EvaluationResult(
        protocol_id=PROTOCOL_ID, protocol_version=PROTOCOL_VERSION,
        fixture_set=cast(Literal["development", "held_out"], fixture_set),
        cases=len(cases), expected_blocks=expected, detected_blocks=detected,
        precision=round(precision, 6), recall=round(recall, 6), false_positives=false_positives,
        missed_blocking_cases=missed, runtime_ms=round((time.perf_counter() - started) * 1000, 3),
        peak_memory_kb=(
            int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) // 1024
            if os.uname().sysname == "Darwin"
            else int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        ),
        limitations=("Frozen synthetic fixtures are not biological validation.",
                     "Held-out cases must not be used to tune rule thresholds."),
        result_digest=evaluation_digest(details),
    ).model_dump(mode="json")
    baseline_detected = sum(
        int(bool(case["baseline_rules"])) for case in cases if case["expected_block"]
    )
    result["baseline"] = {
        "name": "deterministic checklist baseline",
        "expected_block_cases": expected,
        "detected_block_cases": baseline_detected,
        "precision": 1.0 if baseline_detected else 0.0,
        "recall": baseline_detected / max(1, expected),
        "missed_blocking_cases": expected - baseline_detected,
        "limitation": "Baseline covers only explicitly listed fault classes and is not a scientific comparator.",
    }
    result["cases_detail"] = details
    return result

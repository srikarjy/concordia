from __future__ import annotations

import hashlib
import json
import time
from typing import Any
from uuid import UUID, uuid5

from concordia_contracts import Finding

CHECK_VERSION = "1"
CHECK_IDS = (
    "CRED-MISSINGNESS-DISCLOSURE",
    "CRED-COHORT-UNIT-CONSISTENCY",
    "CRED-SPLIT-LEAKAGE",
    "CRED-METADATA-COMPLETENESS",
    "CRED-UNSUPPORTED-CONCLUSION",
    "CRED-DENOMINATOR-MATCH",
    "CRED-INPUT-VERSION",
    "CRED-RESULT-HASH",
    "CRED-CALIBRATION",
    "CRED-REPRODUCIBILITY",
)


def _finding(
    run_id: UUID,
    check_id: str,
    severity: str,
    reason: str,
    evidence_refs: tuple[str, ...],
    limitation: str,
    suggested_review: str,
) -> dict[str, Any]:
    finding = Finding(
        finding_id=uuid5(run_id, check_id),
        check_id=check_id,
        check_version=CHECK_VERSION,
        severity=severity,  # type: ignore[arg-type]
        reason=reason,
        evidence_refs=evidence_refs,
        limitation=limitation,
        suggested_review=suggested_review,
    )
    return finding.model_dump(mode="json")


def _hash_json(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def run_credibility_checks(
    *,
    run_id: UUID,
    dataset_manifest: dict[str, Any],
    quality: dict[str, Any],
    rows: list[dict[str, Any]],
    plan: dict[str, Any],
    result: dict[str, Any],
    manifest: dict[str, Any],
    result_bytes: bytes,
    expected_input_sha256: str | None = None,
    expected_plan_hash: str | None = None,
    available_rules: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Run deterministic, independently interpretable checks over Phase 1/2 artifacts.

    Reasons contain identifiers and metadata only; no row values or suppressed cells are
    copied into the findings. A block finding is a publication gate, including when the
    source warning was previously acknowledged.
    """
    findings: list[dict[str, Any]] = []
    evidence = (str(dataset_manifest.get("dataset_id", "")), str(plan.get("plan_id", "")))
    required = set(CHECK_IDS)
    if available_rules is not None:
        missing_rules = sorted(required - available_rules)
        if missing_rules:
            findings.append(
                _finding(
                    run_id,
                    "CRED-RULES-AVAILABLE",
                    "block",
                    "Required credibility rules are unavailable; publication is refused.",
                    evidence,
                    "An incomplete rule set cannot establish credibility.",
                    "Restore the registered rule set and rerun evaluation.",
                )
            )

    if not bool(quality.get("eligible", False)) or any(
        warning.get("severity") == "block" for warning in quality.get("warnings", [])
    ):
        findings.append(
            _finding(
                run_id,
                "CRED-QUALITY-ELIGIBILITY",
                "block",
                "The Phase 1 quality report is blocked or ineligible.",
                (str(quality.get("quality_report_id", "")),),
                "Acknowledgement records preserve review provenance but do not change eligibility.",
                "Correct the dataset and obtain a new quality report.",
            )
        )

    modalities = dataset_manifest.get("modalities", [])
    missing = {
        str(modality.get("modality_id")): sum(
            not row.get("availability", {}).get(modality.get("modality_id"), False)
            for row in rows
        )
        for modality in modalities
    }
    disclosed = result.get("missing_modality", {})
    if any(count for count in missing.values()):
        if not disclosed or any(modality.get("modality_id") not in disclosed for modality in modalities):
            findings.append(
                _finding(
                    run_id,
                    "CRED-MISSINGNESS-DISCLOSURE",
                    "block",
                    "Observed modality missingness is not disclosed in the result manifest.",
                    evidence,
                    "Missing-modality performance cannot be interpreted without an explicit mask summary.",
                    "Include modality-level missingness and row-level masks before publication.",
                )
            )
        else:
            findings.append(
                _finding(
                    run_id,
                    "CRED-MISSINGNESS-DISCLOSURE",
                    "warning",
                    "Modality missingness is disclosed and remains a limitation of interpretation.",
                    evidence,
                    "A mask documents availability; it does not remove missing-data bias.",
                    "Review missingness patterns before drawing an association conclusion.",
                )
            )

    row_units = {str(row.get("unit")) for row in rows if row.get("unit") is not None}
    result_units = {str(row.get("unit")) for row in result.get("result_rows", []) if row.get("unit")}
    if len(row_units) > 1 or len(result_units) > 1:
        findings.append(
            _finding(
                run_id,
                "CRED-COHORT-UNIT-CONSISTENCY",
                "block",
                "Cohort or result units are inconsistent across the analyzed artifacts.",
                evidence,
                "Mixed units make group comparisons uninterpretable.",
                "Normalize units or split the analysis into compatible subsets.",
            )
        )

    if any(not str(row.get("cohort", "")).strip() for row in rows):
        findings.append(
            _finding(
                run_id,
                "CRED-COHORT-UNIT-CONSISTENCY",
                "block",
                "At least one analyzed row has no stable cohort label.",
                evidence,
                "Unlabeled rows cannot be assigned to the frozen cohort-level split.",
                "Repair cohort labels and create a new immutable input artifact.",
            )
        )

    split = result.get("split", {})
    split_sets = [set(split.get(name, [])) for name in ("train_cohorts", "calibration_cohorts", "test_cohorts")]
    if result.get("method") != "cohort_summary_v1" and (
        any(not current for current in split_sets) or any(
        split_sets[index] & split_sets[other] for index in range(3) for other in range(index + 1, 3)
        )
    ):
        findings.append(
            _finding(
                run_id,
                "CRED-SPLIT-LEAKAGE",
                "block",
                "The frozen evaluation splits are empty or share a cohort.",
                (str(plan.get("plan_id", "")),),
                "Overlapping groups can leak information into held-out evaluation.",
                "Recreate disjoint group splits from the frozen plan seed.",
            )
        )

    if not dataset_manifest.get("source_label") or not dataset_manifest.get("license") or any(
        not item.get("source_ref") or not item.get("unit_policy") for item in modalities
    ):
        findings.append(
            _finding(
                run_id,
                "CRED-METADATA-COMPLETENESS",
                "block",
                "Required source, license, modality provenance, or unit metadata is missing.",
                evidence,
                "A result without provenance cannot be independently interpreted.",
                "Complete the intake metadata and create a new immutable dataset artifact.",
            )
        )

    conclusion = str(result.get("conclusion", "")).lower()
    unsupported_terms = ("causal", "clinical", "treatment", "superior", "proves", "guarantees")
    if any(term in conclusion for term in unsupported_terms):
        findings.append(
            _finding(
                run_id,
                "CRED-UNSUPPORTED-CONCLUSION",
                "block",
                "The proposed conclusion exceeds the observational, associational scope.",
                (str(plan.get("plan_id", "")),),
                "Observational multi-omics results do not establish causation, clinical utility, or superiority.",
                "Replace the conclusion with a qualified descriptive statement.",
            )
        )

    proposed_metrics = result.get("proposed", {})
    if proposed_metrics.get("ece") is not None:
        ece = float(proposed_metrics["ece"])
        findings.append(
            _finding(
                run_id,
                "CRED-CALIBRATION",
                "block" if ece > 0.75 else ("warning" if ece > 0.15 else "info"),
                f"Held-out expected calibration error is {ece:.3f}.",
                (str(plan.get("plan_id", "")),),
                "Calibration is estimated on the held-out fixture and is not clinical validation.",
                "Review calibration and uncertainty before interpreting predictions.",
            )
        )

    counts = result.get("n_rows", {})
    if isinstance(counts, dict) and counts and sum(int(value) for value in counts.values()) != len(rows):
        findings.append(
            _finding(
                run_id,
                "CRED-DENOMINATOR-MATCH",
                "block",
                "Reported split denominators do not match the immutable input row count.",
                evidence,
                "Mismatched denominators can make reported metrics numerically misleading.",
                "Recompute the run from the verified input artifact.",
            )
        )
    test_count = int(counts.get("test", 0)) if isinstance(counts, dict) else 0
    if "predictions" in result and len(result["predictions"]) != test_count:
        findings.append(
            _finding(
                run_id,
                "CRED-DENOMINATOR-MATCH",
                "block",
                "Prediction count does not match the held-out test denominator.",
                (str(plan.get("plan_id", "")),),
                "A result row without a matching denominator is not publishable.",
                "Recompute predictions and metrics from the same frozen split.",
            )
        )

    input_sha = expected_input_sha256 or str(dataset_manifest.get("normalized_sha256", ""))
    if manifest.get("input_sha256") != input_sha or result.get("input_sha256") != input_sha:
        findings.append(
            _finding(
                run_id,
                "CRED-INPUT-VERSION",
                "block",
                "The run references an input digest different from the immutable dataset artifact.",
                evidence,
                "Input drift invalidates reproducibility and comparison.",
                "Discard the run and execute from the verified dataset digest.",
            )
        )
    if expected_plan_hash and manifest.get("plan_hash") != expected_plan_hash:
        findings.append(
            _finding(
                run_id,
                "CRED-INPUT-VERSION",
                "block",
                "The run manifest references a different frozen plan hash.",
                (str(plan.get("plan_id", "")),),
                "A changed plan is a different analysis and cannot reuse this result.",
                "Create a new run from the approved plan.",
            )
        )

    observed_result_hash = hashlib.sha256(result_bytes).hexdigest()
    if manifest.get("result_sha256") != observed_result_hash:
        findings.append(
            _finding(
                run_id,
                "CRED-RESULT-HASH",
                "block",
                "The published result digest does not match the result artifact bytes.",
                (str(manifest.get("result_artifact_id", "")),),
                "A hash mismatch means the result artifact cannot be trusted.",
                "Quarantine the artifact and rerun from the immutable input.",
            )
        )

    required_manifest = (
        "run_id", "plan_id", "dataset_id", "input_artifact_id", "input_sha256",
        "plan_hash", "method_id", "method_version", "source_commit", "lock_digest",
    )
    if any(not manifest.get(field) for field in required_manifest):
        findings.append(
            _finding(
                run_id,
                "CRED-REPRODUCIBILITY",
                "block",
                "The run manifest is incomplete for independent reproduction.",
                evidence,
                "Missing provenance or version metadata prevents a faithful rerun.",
                "Complete the manifest before publishing any evidence bundle.",
            )
        )
    elif manifest.get("source_commit") == "working-tree":
        findings.append(
            _finding(
                run_id,
                "CRED-REPRODUCIBILITY",
                "warning",
                "The run was created from an uncommitted working tree.",
                (str(plan.get("plan_id", "")),),
                "The lock digest and inputs are retained, but source-code identity is weaker than a commit.",
                "Set CONCORDIA_SOURCE_COMMIT to a reviewed commit for release evidence.",
            )
        )

    return findings


def evaluation_digest(payload: Any) -> str:
    return _hash_json(payload)


def evaluate_case(case: dict[str, Any]) -> tuple[bool, list[dict[str, Any]]]:
    started = time.perf_counter()
    findings = run_credibility_checks(
        run_id=UUID(case["run_id"]),
        dataset_manifest=case["dataset_manifest"],
        quality=case["quality"],
        rows=case["rows"],
        plan=case["plan"],
        result=case["result"],
        manifest=case["manifest"],
        result_bytes=case["result_bytes"].encode(),
        expected_input_sha256=case.get("expected_input_sha256"),
        expected_plan_hash=case.get("expected_plan_hash"),
        available_rules=set(case["available_rules"]) if "available_rules" in case else None,
    )
    _ = time.perf_counter() - started
    return any(item["severity"] == "block" for item in findings), findings

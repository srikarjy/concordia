from __future__ import annotations

import hashlib
import html
import json
from pathlib import Path
from string import Template
from typing import Any

from concordia_contracts import EvidenceBundle


def canonical_json(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_json(value: Any) -> str:
    return sha256_bytes(canonical_json(value))


def _permitted_results(result: dict[str, Any]) -> dict[str, Any]:
    allowed = {
        "method", "method_version", "modalities", "split", "n_rows", "baselines",
        "proposed", "missing_modality", "calibration_threshold", "limitations", "runtime_ms",
        "peak_memory_kb", "input_sha256", "plan_hash",
    }
    summary = {key: result[key] for key in sorted(allowed) if key in result}
    groups = [
        {
            key: group[key]
            for key in ("cohort", "n", "mean_outcome", "unit", "lower", "upper", "uncertainty_method", "applicability_status")
            if key in group
        }
        for group in result.get("groups", [])
        if int(group.get("n", 0)) >= 2
    ]
    if groups:
        summary["cohort_summaries"] = groups
    result_rows: list[dict[str, Any]] = []
    for index, row in enumerate(result.get("result_rows", [])):
        permitted_row = {"evidence_id": f"result:{index}"}
        permitted_row.update(
            {
                key: row[key]
                for key in (
                    "metric", "value", "unit", "numerator", "denominator", "lower", "upper",
                    "uncertainty_method", "calibration_status", "modality_mask",
                    "applicability_status", "method_id", "method_version", "limitation",
                )
                if key in row
            }
        )
        result_rows.append(permitted_row)
    summary["result_rows"] = result_rows
    return summary


def build_evidence_payload(
    *,
    bundle: EvidenceBundle,
    plan: dict[str, Any],
    dataset: dict[str, Any],
    quality: dict[str, Any],
    acknowledgement: dict[str, Any] | None,
    manifest: dict[str, Any],
    result: dict[str, Any],
    findings: list[dict[str, Any]],
    artifact_refs: list[dict[str, Any]],
) -> dict[str, Any]:
    limitations = list(manifest.get("limitations", []))
    limitations.extend(item.get("limitation", "") for item in findings if item.get("limitation"))
    payload = {
        "schema_version": "1.0",
        "bundle_id": str(bundle.bundle_id),
        "run_id": str(bundle.run_id),
        "plan": plan,
        "dataset": {
            "dataset_id": dataset.get("dataset_id"),
            "project_id": dataset.get("project_id"),
            "data_category": dataset.get("data_category"),
            "source_label": dataset.get("source_label"),
            "license": dataset.get("license"),
            "modalities": dataset.get("modalities", []),
            "quality_report_id": dataset.get("quality_report_id"),
        },
        "quality": quality,
        "acknowledgement": acknowledgement,
        "manifest": manifest,
        "results": _permitted_results(result),
        "findings": findings,
        "sources": [
            {"evidence_id": f"source:{dataset.get('dataset_id')}", "type": "provenance", "label": dataset.get("source_label", "")},
            {"evidence_id": f"source:plan:{plan.get('plan_id')}", "type": "provenance", "label": "approved analysis plan"},
        ],
        "artifacts": artifact_refs,
        "limitations": tuple(dict.fromkeys(item for item in limitations if item)),
        "bundle_digest": "",
    }
    digest_input = dict(payload)
    digest_input.pop("bundle_digest")
    payload["bundle_digest"] = sha256_json(digest_input)
    return payload


def verify_evidence_payload(payload: dict[str, Any], artifact_root: Path | None = None) -> dict[str, Any]:
    required = {
        "schema_version", "bundle_id", "run_id", "plan", "dataset", "quality",
        "acknowledgement", "manifest", "results", "findings", "sources",
        "artifacts", "limitations", "bundle_digest",
    }
    if not required.issubset(payload):
        raise ValueError("evidence bundle is incomplete")
    observed = str(payload.get("bundle_digest", ""))
    expected_payload = dict(payload)
    expected_payload.pop("bundle_digest", None)
    expected = sha256_json(expected_payload)
    if observed != expected:
        raise ValueError("evidence bundle digest mismatch")
    if payload.get("manifest", {}).get("status") != "published":
        raise ValueError("only published runs can be verified as evidence")
    artifacts = payload.get("artifacts", [])
    if not isinstance(artifacts, list) or not artifacts:
        raise ValueError("evidence bundle has no verified artifact references")
    artifact_by_kind = {str(item.get("kind")): item for item in artifacts}
    manifest = payload["manifest"]
    for kind, manifest_key in (("input", "input_sha256"), ("result", "result_sha256")):
        expected_sha = str(manifest.get(manifest_key, ""))
        if not expected_sha or str(artifact_by_kind.get(kind, {}).get("sha256")) != expected_sha:
            raise ValueError(f"{kind} artifact hash does not match the published manifest")
    for finding in payload["findings"]:
        if not all(finding.get(key) for key in ("finding_id", "check_id", "severity", "reason")):
            raise ValueError("evidence bundle contains an incomplete finding")
    if artifact_root is not None:
        root = artifact_root.resolve()
        for item in artifacts:
            artifact_id = str(item.get("artifact_id", ""))
            expected_sha = str(item.get("sha256", ""))
            path = (root / f"{artifact_id}.bin").resolve()
            if path.parent != root or not path.exists():
                raise ValueError("referenced evidence artifact is unavailable")
            if sha256_bytes(path.read_bytes()) != expected_sha:
                raise ValueError("referenced evidence artifact hash mismatch")
    return {"verified": True, "bundle_id": payload.get("bundle_id"), "artifact_count": len(artifacts)}


_MARKDOWN_TEMPLATE = Template(
    """# Concordia evidence report

## Research objective

$objective

## Dataset and modalities

- Dataset: `$dataset_id`
- Source: `$source_label`
- Category: `$data_category`
- Rows: `$row_count`
- Modalities: $modalities
- Missingness: `$missingness`

## Methodology and estimates

- Method: `$method` (version `$method_version`)
- Split: `$split`
- Calibration: `$calibration`
- Performance summaries: `$performance`

## Credibility findings

$findings

## Limitations

$limitations

## Provenance

- Run: `$run_id`
- Plan hash: `$plan_hash`
- Input hash: `$input_sha256`
- Source commit: `$source_commit`
- Lock digest: `$lock_digest`
- Evidence bundle digest: `$bundle_digest`

This report is descriptive and associational. It does not establish causation, clinical utility, or scientific novelty.
"""
)


def render_markdown(payload: dict[str, Any]) -> str:
    plan = payload["plan"]
    dataset = payload["dataset"]
    quality = payload["quality"]
    manifest = payload["manifest"]
    results = payload["results"]
    findings = payload["findings"]
    objective = plan.get("assumption_notes") or ("Declared observational cohort analysis.",)
    findings_text = "\n".join(
        f"- [{item.get('severity', 'info')}] {item.get('check_id', 'unknown')}: {item.get('reason', '')}"
        for item in findings
    ) or "- No credibility findings were emitted."
    limitations_text = "\n".join(f"- {item}" for item in payload.get("limitations", ())) or "- None recorded."
    return _MARKDOWN_TEMPLATE.substitute(
        objective=" ".join(str(item) for item in objective),
        dataset_id=dataset.get("dataset_id", ""),
        source_label=dataset.get("source_label", ""),
        data_category=dataset.get("data_category", ""),
        row_count=quality.get("row_count", "not reported"),
        modalities=", ".join(str(item.get("modality_id", "")) for item in dataset.get("modalities", [])),
        missingness=json.dumps(quality.get("missingness_summary", {}), sort_keys=True),
        method=results.get("method", manifest.get("method_id", "")),
        method_version=results.get("method_version", manifest.get("method_version", "")),
        split=json.dumps(results.get("split", {}), sort_keys=True),
        calibration=json.dumps({"threshold": results.get("calibration_threshold"), "status": "reported"}, sort_keys=True),
        performance=json.dumps({key: results[key] for key in ("baselines", "proposed", "cohort_summaries") if key in results}, sort_keys=True),
        findings=findings_text,
        limitations=limitations_text,
        run_id=payload.get("run_id", ""),
        plan_hash=manifest.get("plan_hash", ""),
        input_sha256=manifest.get("input_sha256", ""),
        source_commit=manifest.get("source_commit", ""),
        lock_digest=manifest.get("lock_digest", ""),
        bundle_digest=payload.get("bundle_digest", ""),
    )


def render_html(payload: dict[str, Any]) -> str:
    markdown = render_markdown(payload)
    escaped = html.escape(markdown)
    return (
        "<!doctype html><html><head><meta charset='utf-8'><title>Concordia evidence report</title>"
        "<style>body{font:16px system-ui;max-width:960px;margin:2rem auto;padding:0 1rem;white-space:pre-wrap}"
        "code,pre{font-family:ui-monospace,monospace}</style></head><body><pre>"
        + escaped
        + "</pre></body></html>"
    )


def verify_evidence_bundle_file(path: Path, artifact_root: Path | None = None) -> dict[str, Any]:
    payload = json.loads(path.read_bytes())
    if not isinstance(payload, dict):
        raise ValueError("evidence bundle must be a JSON object")
    return verify_evidence_payload(payload, artifact_root)

from __future__ import annotations

import base64
import csv
import hashlib
import io
import json
import math
import multiprocessing
import os
import queue
import random
import resource
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal
from uuid import UUID, uuid4

import numpy as np
from concordia_contracts import (
    AnalysisPlan,
    DataCategory,
    DatasetManifest,
    EvidenceBundle,
    ModalitySpec,
    Project,
    QualityAcknowledgement,
    QualityReport,
    ResultRow,
    Run,
    RunManifest,
    WarningRecord,
)

from .credibility import run_credibility_checks
from .evidence import (
    build_evidence_payload,
    canonical_json,
    render_html,
    render_markdown,
    sha256_bytes,
    verify_evidence_payload,
)


def _now() -> datetime:
    return datetime.now(UTC)


def _digest(value: bytes | str | dict[str, Any]) -> str:
    if isinstance(value, bytes):
        payload = value
    elif isinstance(value, str):
        payload = value.encode()
    else:
        payload = json.dumps(_json(value), sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(payload).hexdigest()


def _json(value: Any) -> Any:
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, tuple):
        return [_json(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _json(item) for key, item in value.items()}
    return value


@dataclass
class DatasetState:
    manifest: DatasetManifest
    quality: QualityReport
    rows: list[dict[str, Any]]
    original_bytes: bytes
    normalized_bytes: bytes
    acknowledgement: QualityAcknowledgement | None = None


@dataclass
class RunState:
    run: Run
    results: dict[str, Any] = field(default_factory=dict)
    findings: list[dict[str, Any]] = field(default_factory=list)
    evidence: EvidenceBundle | None = None
    report: str = ""
    manifest: RunManifest | None = None
    html_report: str = ""
    evidence_payload: dict[str, Any] | None = None


REGISTERED_METHODS: dict[str, tuple[str, str]] = {
    "cohort_summary_v1": ("Descriptive cohort summary", "1"),
    "complete_modality_logistic_v1": ("Complete-modality CPU baseline", "1"),
    "modality_adaptive_gated_linear_v1": ("Mask-aware gated linear model", "1"),
}


def _worker_entry(
    rows: list[dict[str, Any]],
    modalities: tuple[str, ...],
    operation_id: str,
    options: dict[str, Any],
    output: Any,
) -> None:
    """Run a registered method in a fresh bounded-process boundary."""
    worker = ConcordiaWorkflow()
    try:
        result = worker._execute_registered_method(rows, modalities, operation_id, options)
        peak = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        if os.uname().sysname == "Darwin":
            peak //= 1024
        output.put({"ok": True, "result": result, "peak_memory_kb": peak})
    except Exception as exc:
        output.put({"ok": False, "error": str(exc), "error_type": type(exc).__name__})


class ScopeViolation(ValueError):
    pass


class WorkflowError(ValueError):
    pass


class ConcordiaWorkflow:
    """In-process Phase 1-4 workflow used by the local API and SDK.

    The store is intentionally local and injectable. It is suitable for the single-user
    synthetic demo; persistence and authorization adapters remain explicit next steps.
    """

    max_upload_bytes = 20 * 1024 * 1024
    forbidden_header_terms = ("email", "patient", "mrn", "ssn", "address", "phone", "name")

    def __init__(self, repository: Any | None = None) -> None:
        self.repository = repository
        self.projects: dict[UUID, Project] = {}
        self.datasets: dict[UUID, DatasetState] = {}
        self.plans: dict[UUID, AnalysisPlan] = {}
        self.runs: dict[UUID, RunState] = {}
        self._load_ingestion_records()

    def create_project(
        self,
        name: str,
        purpose: str,
        data_category: DataCategory,
        data_policy: str = "permitted_derived_features",
        storage_profile: Literal["local_managed"] = "local_managed",
    ) -> Project:
        project = Project(
            project_id=uuid4(),
            name=name,
            purpose=purpose,
            data_category=data_category,
            data_policy=data_policy,
            storage_profile=storage_profile,
            created_at=_now(),
        )
        self.projects[project.project_id] = project
        self._persist_project(project)
        return project

    def register_dataset(
        self,
        project_id: UUID,
        filename: str,
        payload: bytes,
        source_label: str,
        license_name: str,
        modalities: list[ModalitySpec],
        content_type: str | None = None,
    ) -> tuple[DatasetManifest, QualityReport]:
        if project_id not in self.projects:
            raise WorkflowError("project not found")
        if len(payload) > self.max_upload_bytes:
            raise WorkflowError("upload exceeds the 20 MiB Phase 1 limit")
        if (
            Path(filename).name != filename
            or ".." in filename
            or Path(filename).suffix.lower() not in {".csv", ".parquet"}
        ):
            raise WorkflowError("only a safe local CSV or Parquet filename is accepted")
        if not modalities:
            raise WorkflowError("at least one modality specification is required")
        if len({item.modality_id for item in modalities}) != len(modalities):
            raise WorkflowError("modality IDs must be unique")
        if not source_label.strip() or not license_name.strip():
            raise WorkflowError("source label and license are required")
        extension = Path(filename).suffix.lower()
        accepted_types = {
            ".csv": {None, "text/csv", "text/plain", "application/vnd.ms-excel"},
            ".parquet": {None, "application/octet-stream", "application/vnd.apache.parquet"},
        }
        if content_type not in accepted_types[extension]:
            raise WorkflowError("content type does not match the declared local file format")
        if extension == ".csv":
            if b"\x00" in payload:
                raise WorkflowError("binary or NUL-containing input is rejected")
            try:
                text = payload.decode("utf-8-sig")
            except UnicodeDecodeError as exc:
                raise WorkflowError("input must be UTF-8 CSV") from exc
            reader = csv.DictReader(io.StringIO(text))
            headers = reader.fieldnames or []
            raw_rows = list(reader)
        else:
            if payload[:4] != b"PAR1" or payload[-4:] != b"PAR1":
                raise WorkflowError("Parquet input failed its file signature check")
            try:
                import polars as pl

                table = pl.read_parquet(io.BytesIO(payload))
                headers = table.columns
                raw_rows = table.to_dicts()
            except Exception as exc:
                raise WorkflowError("Parquet input could not be safely parsed") from exc
        if any(
            None in raw or len(raw) != len(headers)
            or (extension == ".csv" and any(value is None for value in raw.values()))
            for raw in raw_rows
        ):
            raise WorkflowError("input rows do not match the declared column schema")
        if len(headers) > 2000:
            raise WorkflowError("input exceeds the 2000-column safety limit")
        required = {"sample_id", "cohort", "outcome"}
        if not required.issubset(headers):
            raise WorkflowError(f"CSV must include columns: {', '.join(sorted(required))}")
        if len(set(headers)) != len(headers):
            raise WorkflowError("input column names must be unique")
        if any(header is None or not str(header).strip() for header in headers):
            raise WorkflowError("input column names must be non-empty")
        lowered = [header.lower() for header in headers]
        if any(term in header for header in lowered for term in self.forbidden_header_terms):
            raise ScopeViolation("direct-identifier-like column rejected by scope policy")
        modality_ids = {item.modality_id for item in modalities}
        modality_columns: dict[str, list[str]] = {item: [] for item in modality_ids}
        metadata_columns = {
            "sample_id", "cohort", "outcome", "group", "time", "aggregate_count",
            "unit", "summary", "missing_count", "source_id", "feature_provenance",
        }
        for header in headers:
            if "__" in header:
                modality, _feature = header.split("__", 1)
                if modality not in modality_ids:
                    raise WorkflowError(f"column {header!r} has no declared modality")
                if any(term in header.lower() for term in ("outcome", "target", "label")):
                    raise WorkflowError(f"target-like feature column {header!r} is not permitted")
                modality_columns[modality].append(header)
            elif header not in metadata_columns:
                raise WorkflowError(f"unrecognized input column {header!r}")
        if any(not columns for columns in modality_columns.values()):
            raise WorkflowError(
                "every declared modality must have at least one modality__feature column"
            )
        rows: list[dict[str, Any]] = []
        seen: set[str] = set()
        for raw in raw_rows:
            sample_id = str(raw.get("sample_id") or "").strip()
            cohort = str(raw.get("cohort") or "").strip()
            if not sample_id or not cohort or sample_id in seen:
                raise WorkflowError(
                    "sample_id and cohort are required and sample_id must be unique"
                )
            seen.add(sample_id)
            try:
                outcome_value = raw.get("outcome")
                outcome = float(outcome_value) if outcome_value is not None else float("")
            except (TypeError, ValueError) as exc:
                raise WorkflowError("outcome must be numeric") from exc
            if not math.isfinite(outcome):
                raise WorkflowError("outcome must be finite")
            row: dict[str, Any] = {"sample_id": sample_id, "cohort": cohort, "outcome": outcome}
            row["modalities"] = {}
            row["availability"] = {}
            row["missingness_mask"] = {}
            for modality, columns in modality_columns.items():
                values: list[float | None] = []
                for column in columns:
                    raw_value = raw.get(column)
                    value = str(raw_value).strip() if raw_value is not None else ""
                    if value == "":
                        values.append(None)
                    else:
                        try:
                            numeric = float(value)
                        except ValueError as exc:
                            raise WorkflowError(f"non-numeric feature value in {column}") from exc
                        if not math.isfinite(numeric):
                            raise WorkflowError(f"non-finite feature value in {column}")
                        values.append(numeric)
                row["modalities"][modality] = values
                row["availability"][modality] = any(value is not None for value in values)
                row["missingness_mask"][modality] = int(not row["availability"][modality])
                spec = next(item for item in modalities if item.modality_id == modality)
                if not row["availability"][modality] and spec.allowed_missingness == "reject":
                    raise WorkflowError(f"missing {modality} features are not allowed by its modality policy")
            rows.append(row)
        if not rows:
            raise WorkflowError("zero-row input is rejected")
        missingness = {
            modality: round(sum(not row["availability"][modality] for row in rows) / len(rows), 6)
            for modality in modality_ids
        }
        warnings: list[WarningRecord] = []
        for modality, fraction in missingness.items():
            if fraction > 0:
                warnings.append(
                    WarningRecord(
                        warning_id=f"missing-{modality}",
                        rule_id="MODALITY_MISSINGNESS",
                        severity="warning",
                        message=f"{fraction:.1%} of rows lack usable {modality} features; explicit masks are retained.",
                    )
                )
        cohorts = {row["cohort"] for row in rows}
        if len(cohorts) < 3:
            warnings.append(
                WarningRecord(
                    warning_id="few-cohorts",
                    rule_id="LEAKAGE_RESISTANT_SPLIT",
                    severity="block",
                    message="At least three cohorts are required for held-out cohort evaluation.",
                )
            )
        normalized = {
            "schema_version": "1.0",
            "rows": rows,
            "modalities": [_json(item.model_dump()) for item in modalities],
            "missingness_summary": missingness,
        }
        normalized_bytes = json.dumps(normalized, sort_keys=True, separators=(",", ":")).encode()
        dataset_id, artifact_id, quality_id = uuid4(), uuid4(), uuid4()
        quality = QualityReport(
            quality_report_id=quality_id,
            dataset_id=dataset_id,
            digest=_digest(normalized_bytes),
            eligible=not any(item.severity == "block" for item in warnings),
            row_count=len(rows),
            modality_inventory=tuple(sorted(modality_ids)),
            missingness_summary=missingness,
            warnings=tuple(warnings),
            blocked_reasons=tuple(item.message for item in warnings if item.severity == "block"),
        )
        quality_eligible = quality.eligible
        manifest = DatasetManifest(
            dataset_id=dataset_id,
            project_id=project_id,
            data_category=self.projects[project_id].data_category,
            source_label=source_label,
            license=license_name,
            modalities=tuple(modalities),
            original_sha256=_digest(payload),
            normalized_artifact_id=artifact_id,
            normalized_sha256=_digest(normalized_bytes),
            quality_status=("blocked" if not quality_eligible else ("review_required" if warnings else "approved")),
            quality_report_id=quality_id,
        )
        if self.repository is not None:
            self.repository.put_artifact(str(artifact_id), normalized_bytes)
        self.datasets[dataset_id] = DatasetState(manifest, quality, rows, payload, normalized_bytes)
        self._persist_dataset(self.datasets[dataset_id])
        return manifest, quality

    def acknowledge(
        self, dataset_id: UUID, warning_ids: list[str], digest: str
    ) -> QualityAcknowledgement:
        state = self._dataset(dataset_id)
        if digest != state.quality.digest:
            raise WorkflowError("quality digest mismatch")
        expected = {item.warning_id for item in state.quality.warnings}
        if set(warning_ids) != expected:
            raise WorkflowError("all current quality warnings must be explicitly acknowledged")
        acknowledgement = QualityAcknowledgement(
            acknowledgement_id=uuid4(),
            dataset_id=dataset_id,
            quality_report_id=state.quality.quality_report_id,
            quality_digest=digest,
            warning_ids=tuple(sorted(warning_ids)),
            acknowledged_at=_now(),
        )
        state.acknowledgement = acknowledgement
        if state.quality.eligible:
            state.manifest = state.manifest.model_copy(update={"quality_status": "approved"})
        self._persist_dataset(state)
        return acknowledgement

    def _persist_project(self, project: Project) -> None:
        if self.repository is not None:
            self.repository.put("project", str(project.project_id), project.model_dump(mode="json"))

    def _persist_dataset(self, state: DatasetState) -> None:
        if self.repository is None:
            return
        self.repository.put(
            "dataset",
            str(state.manifest.dataset_id),
            {
                "manifest": state.manifest.model_dump(mode="json"),
                "quality": state.quality.model_dump(mode="json"),
                "rows": state.rows,
                "original_bytes": base64.b64encode(state.original_bytes).decode(),
                "normalized_bytes": base64.b64encode(state.normalized_bytes).decode(),
                "acknowledgement": state.acknowledgement.model_dump(mode="json")
                if state.acknowledgement
                else None,
            },
        )

    def _load_ingestion_records(self) -> None:
        if self.repository is None:
            return
        for payload in self.repository.list("project"):
            project = Project.model_validate(payload)
            self.projects[project.project_id] = project
        for payload in self.repository.list("dataset"):
            manifest = DatasetManifest.model_validate(payload["manifest"])
            quality = QualityReport.model_validate(payload["quality"])
            normalized_bytes = base64.b64decode(payload["normalized_bytes"])
            try:
                artifact = self.repository.get_artifact(
                    str(manifest.normalized_artifact_id), manifest.normalized_sha256
                )
            except (OSError, ValueError) as exc:
                raise RuntimeError("persisted normalized artifact failed digest verification") from exc
            if artifact != normalized_bytes:
                raise RuntimeError("persisted normalized artifact failed digest verification")
            self.datasets[manifest.dataset_id] = DatasetState(
                manifest,
                quality,
                payload["rows"],
                base64.b64decode(payload["original_bytes"]),
                normalized_bytes,
                QualityAcknowledgement.model_validate(payload["acknowledgement"])
                if payload.get("acknowledgement")
                else None,
            )
        for payload in self.repository.list("analysis_plan"):
            plan = AnalysisPlan.model_validate(payload)
            self.plans[plan.plan_id] = plan
        for payload in self.repository.list("run"):
            run = Run.model_validate(payload["run"])
            evidence = (
                EvidenceBundle.model_validate(payload["evidence"])
                if payload.get("evidence")
                else None
            )
            run_manifest = (
                RunManifest.model_validate(payload["manifest"])
                if payload.get("manifest")
                else None
            )
            if run_manifest and run_manifest.result_artifact_id and run_manifest.result_sha256:
                result_bytes = self.repository.get_artifact(
                    str(run_manifest.result_artifact_id), run_manifest.result_sha256
                )
                if json.loads(result_bytes) != _json(payload.get("results", {})):
                    raise RuntimeError("persisted result artifact failed digest verification")
            evidence_payload = payload.get("evidence_payload")
            html_report = payload.get("html_report", "")
            if evidence_payload is not None:
                try:
                    verify_evidence_payload(evidence_payload)
                except (TypeError, ValueError, KeyError) as exc:
                    raise RuntimeError("persisted evidence bundle failed verification") from exc
                if evidence and evidence.bundle_artifact_id and evidence.bundle_sha256:
                    bundle_bytes = self.repository.get_artifact(
                        str(evidence.bundle_artifact_id), evidence.bundle_sha256
                    )
                    if json.loads(bundle_bytes) != evidence_payload:
                        raise RuntimeError("persisted evidence bundle failed digest verification")
                if evidence and evidence.markdown_report_artifact_id and evidence.markdown_report_sha256:
                    report_bytes = self.repository.get_artifact(
                        str(evidence.markdown_report_artifact_id), evidence.markdown_report_sha256
                    )
                    if report_bytes.decode() != payload.get("report", ""):
                        raise RuntimeError("persisted markdown report failed digest verification")
                if evidence and evidence.html_report_artifact_id and evidence.html_report_sha256:
                    html_bytes = self.repository.get_artifact(
                        str(evidence.html_report_artifact_id), evidence.html_report_sha256
                    )
                    if html_bytes.decode() != html_report:
                        raise RuntimeError("persisted html report failed digest verification")
            self.runs[run.run_id] = RunState(
                run,
                payload.get("results", {}),
                payload.get("findings", []),
                evidence,
                payload.get("report", ""),
                run_manifest,
                html_report,
                evidence_payload,
            )

    def _persist_plan(self, plan: AnalysisPlan) -> None:
        if self.repository is not None:
            self.repository.put("analysis_plan", str(plan.plan_id), plan.model_dump(mode="json"))

    def _persist_run(self, state: RunState) -> None:
        if self.repository is None:
            return
        self.repository.put(
            "run",
            str(state.run.run_id),
            {
                "run": state.run.model_dump(mode="json"),
                "results": state.results,
                "findings": state.findings,
                "evidence": state.evidence.model_dump(mode="json") if state.evidence else None,
                "report": state.report,
                "manifest": state.manifest.model_dump(mode="json") if state.manifest else None,
                "html_report": state.html_report,
                "evidence_payload": state.evidence_payload,
            },
        )

    def create_plan(self, plan: AnalysisPlan) -> AnalysisPlan:
        if plan.state != "draft":
            raise WorkflowError("new analysis plans must start in draft state")
        state = self._dataset(plan.dataset_id)
        if self.repository is not None:
            persisted_input = self.repository.get_artifact(
                str(state.manifest.normalized_artifact_id), state.manifest.normalized_sha256
            )
            if persisted_input != state.normalized_bytes:
                raise WorkflowError("input artifact failed digest verification")
        if state.quality.warnings and state.acknowledgement is None:
            raise WorkflowError("acknowledge dataset warnings before planning")
        if not state.quality.eligible:
            raise WorkflowError("dataset quality is blocked; correct the input before planning")
        acknowledgement_id = (
            state.acknowledgement.acknowledgement_id
            if state.acknowledgement is not None
            else state.quality.quality_report_id
        )
        if plan.quality_acknowledgement_id != acknowledgement_id:
            raise WorkflowError("plan acknowledgement does not match the dataset review")
        if plan.artifact_sha256 != state.manifest.normalized_sha256:
            raise WorkflowError("plan artifact digest does not match dataset")
        if plan.operation_id not in REGISTERED_METHODS:
            raise WorkflowError(f"method {plan.operation_id!r} is not registered")
        if (
            plan.resource_limits.get("memory_mb", 2048) < 64
            or plan.resource_limits.get("memory_mb", 2048) > 2048
            or plan.resource_limits.get("deadline_seconds", 60) < 1
            or plan.resource_limits.get("deadline_seconds", 60) > 60
        ):
            raise WorkflowError("resource limits exceed the local Phase 2 CPU policy")
        if plan.plan_id in self.plans:
            raise WorkflowError("analysis plan IDs are immutable and cannot be reused")
        computed = _digest(
            {
                key: value
                for key, value in plan.model_dump(mode="json").items()
                if key not in {"plan_id", "plan_hash", "state"}
            }
        )
        if computed != plan.plan_hash:
            raise WorkflowError("plan hash mismatch")
        self.plans[plan.plan_id] = plan
        self._persist_plan(plan)
        return plan

    def approve_plan(self, plan_id: UUID, plan_hash: str) -> AnalysisPlan:
        plan = self._plan(plan_id)
        if plan.state != "draft":
            raise WorkflowError("only draft plans can be approved")
        if plan.plan_hash != plan_hash:
            raise WorkflowError("approval hash mismatch")
        approved = plan.model_copy(update={"state": "approved"})
        self.plans[plan_id] = approved
        self._persist_plan(approved)
        return approved

    def execute(self, plan_id: UUID, idempotency_key: str | None = None) -> RunState:
        plan = self._plan(plan_id)
        if plan.state != "approved":
            raise WorkflowError("approve the plan before starting a run")
        if idempotency_key:
            for existing in self.runs.values():
                if existing.run.idempotency_key == idempotency_key:
                    if existing.run.plan_id != plan_id:
                        raise WorkflowError("idempotency key was already used for another plan")
                    return existing
        state = self._dataset(plan.dataset_id)
        run_id = uuid4()
        started = time.perf_counter()
        resource_limits = {"memory_mb": 2048, "deadline_seconds": 60, **plan.resource_limits}
        run = Run(
            run_id=run_id,
            plan_id=plan.plan_id,
            plan_hash=plan.plan_hash,
            status="running",
            stage="queued",
            attempt=1,
            resource_limits=resource_limits,
            created_at=_now(),
            idempotency_key=idempotency_key,
        )
        modalities = tuple(item.modality_id for item in state.manifest.modalities)
        if plan.validated_options.get("cancel_requested"):
            return self._finalize_terminal_run(
                run, state, plan, "cancelled", "CANCEL_REQUESTED", started
            )
        if len(state.rows) < 6 or len({row["cohort"] for row in state.rows}) < 3:
            return self._finalize_terminal_run(
                run, state, plan, "failed", "INSUFFICIENT_SAMPLES", started
            )
        deadline = float(plan.validated_options.get("timeout_seconds", resource_limits["deadline_seconds"]))
        context = multiprocessing.get_context("spawn")
        output = context.Queue()
        process = context.Process(
            target=_worker_entry,
            args=(state.rows, modalities, plan.operation_id, plan.validated_options, output),
        )
        process.start()
        process.join(max(0.001, deadline))
        if process.is_alive():
            process.terminate()
            process.join(2)
            return self._finalize_terminal_run(
                run, state, plan, "failed", "DEADLINE_EXCEEDED", started
            )
        try:
            worker_output = output.get(timeout=2)
        except queue.Empty:
            return self._finalize_terminal_run(
                run, state, plan, "failed", "WORKER_NO_RESULT", started
            )
        if not worker_output.get("ok"):
            return self._finalize_terminal_run(
                run, state, plan, "failed", str(worker_output.get("error_type", "WORKER_ERROR")), started
            )
        result = worker_output["result"]
        result["runtime_ms"] = round((time.perf_counter() - started) * 1000, 3)
        result["peak_memory_kb"] = int(worker_output.get("peak_memory_kb", 0))
        result["method_version"] = REGISTERED_METHODS[plan.operation_id][1]
        result["input_sha256"] = state.manifest.normalized_sha256
        result["plan_hash"] = plan.plan_hash
        result["result_rows"] = self._typed_result_rows(run_id, plan, result)
        result_bytes = json.dumps(_json(result), sort_keys=True, separators=(",", ":")).encode()
        result_sha256 = _digest(result_bytes)
        provisional_manifest = {
            "run_id": run_id,
            "plan_id": plan.plan_id,
            "dataset_id": plan.dataset_id,
            "input_artifact_id": state.manifest.normalized_artifact_id,
            "input_sha256": state.manifest.normalized_sha256,
            "plan_hash": plan.plan_hash,
            "method_id": plan.operation_id,
            "method_version": REGISTERED_METHODS[plan.operation_id][1],
            "source_commit": os.environ.get("CONCORDIA_SOURCE_COMMIT", "working-tree"),
            "lock_digest": self._lock_digest(),
            "result_sha256": result_sha256,
        }
        findings = run_credibility_checks(
            run_id=run_id,
            dataset_manifest=state.manifest.model_dump(mode="json"),
            quality=state.quality.model_dump(mode="json"),
            rows=state.rows,
            plan=plan.model_dump(mode="json"),
            result=result,
            manifest=provisional_manifest,
            result_bytes=result_bytes,
            expected_input_sha256=state.manifest.normalized_sha256,
            expected_plan_hash=plan.plan_hash,
        )
        blocking_findings = [item for item in findings if item["severity"] == "block"]
        if blocking_findings:
            return self._finalize_terminal_run(
                run, state, plan, "blocked", "CREDIBILITY_BLOCK", started, findings=blocking_findings
            )
        diagnostic_bytes = json.dumps(_json(findings), sort_keys=True, separators=(",", ":")).encode()
        result_artifact_id, diagnostic_artifact_id, manifest_id = uuid4(), uuid4(), uuid4()
        if self.repository is not None:
            self.repository.put_artifact(str(result_artifact_id), result_bytes)
            self.repository.put_artifact(str(diagnostic_artifact_id), diagnostic_bytes)
        limitations = tuple(item["limitation"] for item in findings if item.get("limitation")) + (
            "Synthetic and small-fixture metrics are not evidence of superiority or biological validity.",
        )
        manifest_payload = {
            "run_manifest_id": manifest_id,
            "run_id": run_id,
            "plan_id": plan.plan_id,
            "dataset_id": plan.dataset_id,
            "input_artifact_id": state.manifest.normalized_artifact_id,
            "input_sha256": state.manifest.normalized_sha256,
            "plan_hash": plan.plan_hash,
            "method_id": plan.operation_id,
            "method_version": REGISTERED_METHODS[plan.operation_id][1],
            "source_commit": os.environ.get("CONCORDIA_SOURCE_COMMIT", "working-tree"),
            "lock_digest": self._lock_digest(),
            "runtime_ms": result["runtime_ms"],
            "peak_memory_kb": result["peak_memory_kb"],
            "status": "published",
            "result_artifact_id": result_artifact_id,
            "diagnostic_artifact_id": diagnostic_artifact_id,
            "result_sha256": _digest(result_bytes),
            "diagnostic_sha256": _digest(diagnostic_bytes),
            "split_manifest": result.get("split", {}),
            "calibration_manifest": {"threshold": result.get("calibration_threshold")},
            "missing_modality_manifest": result.get("missing_modality", {}),
            "limitations": limitations,
            "created_at": _now(),
        }
        manifest_payload["manifest_digest"] = _digest(manifest_payload)
        manifest = RunManifest.model_validate(manifest_payload)
        bundle_id = uuid4()
        bundle_artifact_id, markdown_artifact_id, html_artifact_id = uuid4(), uuid4(), uuid4()
        artifact_refs = [
            {
                "artifact_id": str(state.manifest.normalized_artifact_id),
                "kind": "input",
                "sha256": state.manifest.normalized_sha256,
            },
            {"artifact_id": str(result_artifact_id), "kind": "result", "sha256": _digest(result_bytes)},
            {"artifact_id": str(diagnostic_artifact_id), "kind": "diagnostic", "sha256": _digest(diagnostic_bytes)},
        ]
        bundle_seed = EvidenceBundle(
            bundle_id=bundle_id,
            run_id=run_id,
            manifest_digest=manifest.manifest_digest,
            source_refs=(state.manifest.normalized_artifact_id,),
            result_refs=(result_artifact_id,),
            findings=tuple(UUID(item["finding_id"]) for item in findings if item.get("finding_id")),
            chart_specs=(),
            provenance={
                "dataset_sha256": state.manifest.normalized_sha256,
                "method": plan.operation_id,
                "plan_hash": plan.plan_hash,
            },
            limitations=limitations,
            bundle_digest="0" * 64,
        )
        evidence_payload = build_evidence_payload(
            bundle=bundle_seed,
            plan=_json(plan.model_dump()),
            dataset=_json(state.manifest.model_dump()),
            quality=_json(state.quality.model_dump()),
            acknowledgement=(
                _json(state.acknowledgement.model_dump()) if state.acknowledgement else None
            ),
            manifest=_json(manifest.model_dump()),
            result=_json(result),
            findings=_json(findings),
            artifact_refs=artifact_refs,
        )
        markdown_report = render_markdown(evidence_payload)
        html_report = render_html(evidence_payload)
        bundle_bytes = json.dumps(evidence_payload, sort_keys=True, separators=(",", ":")).encode()
        markdown_bytes = markdown_report.encode()
        html_bytes = html_report.encode()
        bundle = bundle_seed.model_copy(
            update={
                "bundle_digest": evidence_payload["bundle_digest"],
                "bundle_artifact_id": bundle_artifact_id,
                "bundle_sha256": sha256_bytes(bundle_bytes),
                "markdown_report_artifact_id": markdown_artifact_id,
                "markdown_report_sha256": sha256_bytes(markdown_bytes),
                "html_report_artifact_id": html_artifact_id,
                "html_report_sha256": sha256_bytes(html_bytes),
                "created_at": _now(),
            }
        )
        if self.repository is not None:
            self.repository.put_artifact(str(bundle_artifact_id), bundle_bytes)
            self.repository.put_artifact(str(markdown_artifact_id), markdown_bytes)
            self.repository.put_artifact(str(html_artifact_id), html_bytes)
            self.repository.index_evidence_document(
                f"report:{run_id}", str(run_id), str(bundle_artifact_id), "report", "evidence report", markdown_report
            )
            for finding in findings:
                self.repository.index_evidence_document(
                    str(finding["finding_id"]), str(run_id), str(bundle_artifact_id), "finding",
                    str(finding["check_id"]), str(finding["reason"]),
                )
        run = run.model_copy(
            update={
                "status": "published",
                "stage": "published",
                "result_refs": (result_artifact_id,),
                "run_manifest_id": manifest_id,
                "result_artifact_id": result_artifact_id,
                "diagnostic_artifact_id": diagnostic_artifact_id,
                "evidence_bundle_id": bundle.bundle_id,
                "evidence_artifact_id": bundle_artifact_id,
                "markdown_report_artifact_id": markdown_artifact_id,
                "html_report_artifact_id": html_artifact_id,
            }
        )
        run_state = RunState(
            run,
            result,
            findings,
            bundle,
            markdown_report,
            manifest,
            html_report,
            evidence_payload,
        )
        self.runs[run_id] = run_state
        self._persist_run(run_state)
        return run_state

    @staticmethod
    def _typed_result_rows(run_id: UUID, plan: AnalysisPlan, result: dict[str, Any]) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for prediction in result.get("predictions", []):
            rows.append(
                ResultRow(
                    result_id=uuid4(),
                    run_id=run_id,
                    metric="prediction_probability",
                    value=float(prediction["p"]),
                    unit="probability",
                    modality_mask=prediction["modality_mask"],
                    applicability_status="estimable",
                    method_id=plan.operation_id,
                    method_version=REGISTERED_METHODS[plan.operation_id][1],
                    limitation="Synthetic held-out prediction; not a clinical probability.",
                ).model_dump(mode="json")
            )
        for group in result.get("groups", []):
            rows.append(
                ResultRow(
                    result_id=uuid4(),
                    run_id=run_id,
                    metric="mean_outcome",
                    value=group["mean_outcome"],
                    unit=group["unit"],
                    denominator=group["n"],
                    lower=group["lower"],
                    upper=group["upper"],
                    uncertainty_method=group["uncertainty_method"],
                    applicability_status=group["applicability_status"],
                    method_id=plan.operation_id,
                    method_version=REGISTERED_METHODS[plan.operation_id][1],
                    limitation="Descriptive association only; no causal interpretation.",
                ).model_dump(mode="json")
            )
        return rows

    def _finalize_terminal_run(
        self,
        run: Run,
        state: DatasetState,
        plan: AnalysisPlan,
        status: str,
        failure_code: str,
        started: float,
        findings: list[dict[str, Any]] | None = None,
    ) -> RunState:
        manifest_id = uuid4()
        manifest_payload = {
            "run_manifest_id": manifest_id,
            "run_id": run.run_id,
            "plan_id": plan.plan_id,
            "dataset_id": plan.dataset_id,
            "input_artifact_id": state.manifest.normalized_artifact_id,
            "input_sha256": state.manifest.normalized_sha256,
            "plan_hash": plan.plan_hash,
            "method_id": plan.operation_id,
            "method_version": REGISTERED_METHODS.get(plan.operation_id, ("", "0"))[1],
            "source_commit": os.environ.get("CONCORDIA_SOURCE_COMMIT", "working-tree"),
            "lock_digest": self._lock_digest(),
            "runtime_ms": round((time.perf_counter() - started) * 1000, 3),
            "peak_memory_kb": 0,
            "status": status,
            "limitations": (f"Run did not publish results: {failure_code}.",),
            "created_at": _now(),
        }
        manifest_payload["manifest_digest"] = _digest(manifest_payload)
        manifest = RunManifest.model_validate(manifest_payload)
        terminal = run.model_copy(
            update={"status": status, "stage": status, "failure_code": failure_code, "run_manifest_id": manifest_id}
        )
        diagnostic_findings = findings or [{"id": failure_code, "severity": "block", "message": failure_code}]
        run_state = RunState(terminal, {}, diagnostic_findings, None, "", manifest)
        self.runs[run.run_id] = run_state
        self._persist_run(run_state)
        return run_state

    @staticmethod
    def _lock_digest() -> str:
        lockfile = Path("uv.lock")
        return _digest(lockfile.read_bytes()) if lockfile.exists() else _digest("lockfile-unavailable")

    def _execute_registered_method(
        self,
        rows: list[dict[str, Any]],
        modalities: tuple[str, ...],
        operation_id: str,
        options: dict[str, Any],
    ) -> dict[str, Any]:
        if operation_id == "cohort_summary_v1":
            return self._cohort_summary(rows)
        if operation_id == "complete_modality_logistic_v1":
            return self._benchmark(rows, modalities, options, require_complete=True)
        if operation_id == "modality_adaptive_gated_linear_v1":
            return self._benchmark(rows, modalities, options, require_complete=False)
        raise WorkflowError(f"method {operation_id!r} is not registered")

    @staticmethod
    def _cohort_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
        groups: list[dict[str, Any]] = []
        for cohort in sorted({row["cohort"] for row in rows}):
            values = np.asarray([row["outcome"] for row in rows if row["cohort"] == cohort], dtype=float)
            count = int(len(values))
            mean = float(np.mean(values)) if count else None
            lower: float | None = None
            upper: float | None = None
            if count > 1:
                assert mean is not None
                standard_error = float(np.std(values, ddof=1) / math.sqrt(count))
                lower = mean - 1.96 * standard_error
                upper = mean + 1.96 * standard_error
                uncertainty_method = "normal_approximation_95pct"
            else:
                uncertainty_method = "not_estimable_single_observation"
            groups.append({
                "cohort": cohort,
                "n": count,
                "mean_outcome": None if mean is None else round(mean, 6),
                "unit": "outcome_units",
                "lower": None if lower is None else round(lower, 6),
                "upper": None if upper is None else round(upper, 6),
                "uncertainty_method": uncertainty_method,
                "applicability_status": "estimable" if count > 1 else "not_estimable",
            })
        return {
            "method": "cohort_summary_v1",
            "groups": groups,
            "n_rows": len(rows),
            "limitations": ["Descriptive association only; no causal or clinical interpretation."],
        }

    def _benchmark(
        self,
        rows: list[dict[str, Any]],
        modalities: tuple[str, ...],
        options: dict[str, Any],
        require_complete: bool = False,
    ) -> dict[str, Any]:
        seed = int(options.get("seed", 17))
        rng = random.Random(seed)
        cohorts = sorted({row["cohort"] for row in rows})
        if len(cohorts) < 3:
            raise WorkflowError("at least three cohorts are required for evaluation")
        rng.shuffle(cohorts)
        n_train = max(1, int(len(cohorts) * 0.6))
        n_cal = max(1, int(len(cohorts) * 0.2))
        train_cohorts = set(cohorts[:n_train])
        cal_cohorts = set(cohorts[n_train : n_train + n_cal])
        test_cohorts = set(cohorts[n_train + n_cal :]) or {cohorts[-1]}
        train = [row for row in rows if row["cohort"] in train_cohorts]
        calibration = [row for row in rows if row["cohort"] in cal_cohorts]
        test = [row for row in rows if row["cohort"] in test_cohorts]
        if not calibration or not test:
            raise WorkflowError("split produced an empty calibration or test cohort")
        if require_complete and any(
            not all(row["availability"][modality] for modality in modalities) for row in test
        ):
            return {
                "seed": seed,
                "method": "complete_modality_logistic_v1",
                "modalities": list(modalities),
                "n_rows": {"train": len(train), "calibration": len(calibration), "test": len(test)},
                "baselines": {"complete_modality": {"applicability_status": "not_estimable", "n": len(test)}},
                "proposed": {"applicability_status": "not_estimable", "n": len(test)},
                "missing_modality": {modality: {"applicability_status": "not_estimable"} for modality in modalities},
                "limitations": ["Complete-modality baseline is not estimable because test rows are missing a modality."],
                "split": {"train_cohorts": sorted(train_cohorts), "calibration_cohorts": sorted(cal_cohorts), "test_cohorts": sorted(test_cohorts)},
            }
        x_train = np.asarray([self._features(row, modalities) for row in train], dtype=float)
        y_train = np.asarray([row["outcome"] for row in train], dtype=float)
        x_cal = np.asarray([self._features(row, modalities) for row in calibration], dtype=float)
        x_test = np.asarray([self._features(row, modalities) for row in test], dtype=float)
        y_test = np.asarray([row["outcome"] for row in test], dtype=float)
        proposed = self._fit_logistic(x_train, y_train)
        proposed_cal = self._predict(proposed, x_cal)
        proposed_test = self._predict(proposed, x_test)
        majority = float(np.mean(y_train))
        baseline_test = np.full_like(y_test, majority)
        threshold = (
            float(np.quantile(np.abs(proposed_cal - 0.5), 0.2) + 0.5)
            if len(proposed_cal) > 1
            else 0.6
        )
        proposed_metrics = self._metrics(y_test, proposed_test, threshold)
        baseline_metrics = self._metrics(y_test, baseline_test, 0.0)
        missing_eval: dict[str, Any] = {}
        for index, modality in enumerate(modalities):
            masked = x_test.copy()
            masked[:, index] = 0.0
            masked[:, len(modalities) + index] = 0.0
            missing_eval[modality] = self._metrics(
                y_test, self._predict(proposed, masked), threshold
            )
        return {
            "seed": seed,
            "method": "modality_adaptive_gated_linear_v1",
            "modalities": list(modalities),
            "split": {
                "train_cohorts": sorted(train_cohorts),
                "calibration_cohorts": sorted(cal_cohorts),
                "test_cohorts": sorted(test_cohorts),
            },
            "n_rows": {"train": len(train), "calibration": len(calibration), "test": len(test)},
            "baselines": {"majority": baseline_metrics},
            "proposed": proposed_metrics,
            "missing_modality": missing_eval,
            "calibration_threshold": threshold,
            "predictions": [
                {
                    "sample_id": row["sample_id"],
                    "y": float(y),
                    "p": float(p),
                    "modality_mask": {modality: int(row["availability"][modality]) for modality in modalities},
                }
                for row, y, p in zip(test, y_test, proposed_test, strict=True)
            ],
            "limitations": ["Synthetic and small-fixture metrics are not evidence of superiority or biological validity."],
        }

    @staticmethod
    def _features(row: dict[str, Any], modalities: tuple[str, ...]) -> list[float]:
        means: list[float] = []
        masks: list[float] = []
        for modality in modalities:
            values = [value for value in row["modalities"][modality] if value is not None]
            means.append(float(np.mean(values)) if values else 0.0)
            masks.append(float(row["availability"][modality]))
        return means + masks

    @staticmethod
    def _fit_logistic(x: np.ndarray, y: np.ndarray) -> np.ndarray:
        x_aug = np.column_stack([np.ones(len(x)), x])
        weights = np.zeros(x_aug.shape[1])
        for _ in range(600):
            probabilities = 1 / (1 + np.exp(-np.clip(x_aug @ weights, -30, 30)))
            gradient = (x_aug.T @ (probabilities - y)) / max(1, len(y)) + 0.01 * np.r_[
                0, weights[1:]
            ]
            weights -= 0.15 * gradient
        return weights

    @staticmethod
    def _predict(weights: np.ndarray, x: np.ndarray) -> np.ndarray:
        x_aug = np.column_stack([np.ones(len(x)), x])
        return np.asarray(1 / (1 + np.exp(-np.clip(x_aug @ weights, -30, 30))))

    @staticmethod
    def _metrics(
        y: np.ndarray, probabilities: np.ndarray, abstain_threshold: float
    ) -> dict[str, Any]:
        predicted = probabilities >= 0.5
        confidence = np.maximum(probabilities, 1 - probabilities)
        abstain = (
            confidence < abstain_threshold
            if abstain_threshold > 0.5
            else np.zeros(len(y), dtype=bool)
        )
        brier = float(np.mean((probabilities - y) ** 2))
        ece = 0.0
        for lower, upper in ((0.0, 0.5), (0.5, 0.75), (0.75, 1.01)):
            mask = (confidence >= lower) & (confidence < upper)
            if np.any(mask):
                ece += float(np.mean(mask)) * abs(
                    float(np.mean(confidence[mask])) - float(np.mean(predicted[mask] == y[mask]))
                )
        return {
            "accuracy": round(float(np.mean(predicted == y)), 6),
            "brier": round(brier, 6),
            "ece": round(ece, 6),
            "abstain_rate": round(float(np.mean(abstain)), 6),
            "n": int(len(y)),
        }

    @staticmethod
    def _findings(quality: QualityReport, result: dict[str, Any]) -> list[dict[str, Any]]:
        findings = [
            {
                "id": warning.warning_id,
                "severity": warning.severity,
                "message": warning.message,
                "limitation": warning.message,
            }
            for warning in quality.warnings
        ]
        proposed = result.get("proposed")
        if proposed and proposed.get("ece") is not None:
            ece = float(proposed["ece"])
            findings.append(
                {
                    "id": "calibration",
                    "severity": "warning" if ece > 0.15 else "info",
                    "message": f"Held-out expected calibration error is {ece:.3f}.",
                    "limitation": "Calibration is estimated on the synthetic held-out split and is not clinical validation.",
                }
            )
        else:
            findings.append(
                {
                    "id": "calibration-not-applicable",
                    "severity": "info",
                    "message": "Calibration is not applicable to this descriptive operation.",
                    "limitation": "Descriptive summaries do not estimate predictive calibration.",
                }
            )
        return findings

    @staticmethod
    def _render_report(
        manifest: DatasetManifest,
        result: dict[str, Any],
        findings: list[dict[str, Any]],
        bundle: EvidenceBundle,
    ) -> str:
        if result.get("method") == "cohort_summary_v1":
            lines = [
                "# Concordia reproducible descriptive report", "", "## Cohort summaries", "",
                "| Cohort | N | Mean outcome | 95% lower | 95% upper | Status |",
                "|---|---:|---:|---:|---:|---|",
            ]
            for group in result["groups"]:
                lines.append(
                    f"| {group['cohort']} | {group['n']} | {group['mean_outcome']} | {group['lower']} | {group['upper']} | {group['applicability_status']} |"
                )
            lines += ["", "Descriptive association only; no causal or clinical interpretation.", ""]
            return "\n".join(lines)
        lines = [
            "# Concordia reproducible evidence report",
            "",
            "## Scope",
            "Synthetic or permitted derived multi-omics observational data only. Results are associational and not clinical or causal.",
            "",
            "## Evaluation",
            f"Method: `{result['method']}`",
            f"Modalities: {', '.join(result['modalities'])}",
            f"Split: `{json.dumps(result['split'], sort_keys=True)}`",
            "",
            "| Method | Accuracy | Brier | ECE | Abstain rate |",
            "|---|---:|---:|---:|---:|",
        ]
        for name, metrics in [
            ("Majority baseline", result["baselines"]["majority"]),
            ("Mask-aware gated model", result["proposed"]),
        ]:
            lines.append(
                f"| {name} | {metrics['accuracy']:.3f} | {metrics['brier']:.3f} | {metrics['ece']:.3f} | {metrics['abstain_rate']:.3f} |"
            )
        lines += ["", "## Missing-modality stress test", ""]
        for modality, metrics in result["missing_modality"].items():
            lines.append(
                f"- Without `{modality}`: accuracy {metrics['accuracy']:.3f}, Brier {metrics['brier']:.3f}, ECE {metrics['ece']:.3f}."
            )
        lines += [
            "",
            "## Findings and limitations",
            *[f"- [{item['severity']}] {item.get('reason', item.get('message', 'finding'))}" for item in findings],
            "",
            f"Evidence bundle digest: `{bundle.bundle_digest}`",
            "",
            "Generated deterministically by Concordia; no language model contributed numeric values.",
        ]
        return "\n".join(lines) + "\n"

    def _dataset(self, dataset_id: UUID) -> DatasetState:
        try:
            return self.datasets[dataset_id]
        except KeyError as exc:
            raise WorkflowError("dataset not found") from exc

    def _plan(self, plan_id: UUID) -> AnalysisPlan:
        try:
            return self.plans[plan_id]
        except KeyError as exc:
            raise WorkflowError("analysis plan not found") from exc

    def get_run(self, run_id: UUID) -> RunState:
        try:
            return self.runs[run_id]
        except KeyError as exc:
            raise WorkflowError("run not found") from exc

    def get_verified_evidence(self, run_id: UUID) -> dict[str, Any]:
        state = self.get_run(run_id)
        if state.run.status != "published" or state.evidence_payload is None:
            raise WorkflowError("evidence bundle is unavailable for this run")
        artifact_root = self.repository.artifacts.root if self.repository is not None else None
        try:
            verify_evidence_payload(state.evidence_payload, artifact_root)
            if self.repository is not None and state.evidence is not None:
                if state.evidence.bundle_artifact_id and state.evidence.bundle_sha256:
                    bundle_bytes = self.repository.get_artifact(
                        str(state.evidence.bundle_artifact_id), state.evidence.bundle_sha256
                    )
                    if canonical_json(json.loads(bundle_bytes)) != canonical_json(state.evidence_payload):
                        raise ValueError("stored evidence bundle does not match verified state")
                for artifact_id, expected_sha in (
                    (state.evidence.markdown_report_artifact_id, state.evidence.markdown_report_sha256),
                    (state.evidence.html_report_artifact_id, state.evidence.html_report_sha256),
                ):
                    if artifact_id and expected_sha:
                        self.repository.get_artifact(str(artifact_id), expected_sha)
        except (TypeError, ValueError, KeyError) as exc:
            raise WorkflowError("evidence bundle failed verification") from exc
        except OSError as exc:
            raise WorkflowError("evidence artifact is unavailable") from exc
        return state.evidence_payload

    def get_report(self, run_id: UUID, report_format: Literal["markdown", "html"] = "markdown") -> str:
        state = self.get_run(run_id)
        self.get_verified_evidence(run_id)
        if self.repository is not None and state.evidence is not None:
            if report_format == "html":
                artifact_id, expected_sha = (
                    state.evidence.html_report_artifact_id,
                    state.evidence.html_report_sha256,
                )
            else:
                artifact_id, expected_sha = (
                    state.evidence.markdown_report_artifact_id,
                    state.evidence.markdown_report_sha256,
                )
            if artifact_id and expected_sha:
                try:
                    report_bytes = self.repository.get_artifact(str(artifact_id), expected_sha)
                    return bytes(report_bytes).decode()
                except (OSError, UnicodeDecodeError, ValueError) as exc:
                    raise WorkflowError("report artifact failed verification") from exc
        if report_format == "html":
            return state.html_report
        return state.report

    def get_verified_artifact(self, artifact_id: UUID) -> tuple[bytes, str]:
        if self.repository is None:
            raise WorkflowError("managed artifact storage is unavailable")
        for state in self.runs.values():
            if state.run.status != "published" or state.evidence is None or state.manifest is None:
                continue
            refs: dict[UUID, tuple[str, str]] = {}
            if state.evidence.bundle_artifact_id and state.evidence.bundle_sha256:
                refs[state.evidence.bundle_artifact_id] = (state.evidence.bundle_sha256, "application/json")
            if state.evidence.markdown_report_artifact_id and state.evidence.markdown_report_sha256:
                refs[state.evidence.markdown_report_artifact_id] = (state.evidence.markdown_report_sha256, "text/markdown")
            if state.evidence.html_report_artifact_id and state.evidence.html_report_sha256:
                refs[state.evidence.html_report_artifact_id] = (state.evidence.html_report_sha256, "text/html")
            if state.manifest.result_artifact_id and state.manifest.result_sha256:
                refs[state.manifest.result_artifact_id] = (state.manifest.result_sha256, "application/json")
            if artifact_id in refs:
                expected_sha, content_type = refs[artifact_id]
                try:
                    return self.repository.get_artifact(str(artifact_id), expected_sha), content_type
                except (OSError, ValueError) as exc:
                    raise WorkflowError("artifact failed verification") from exc
        raise WorkflowError("artifact is not an authorized published evidence artifact")

    def search_evidence(self, query: str, limit: int = 20) -> list[dict[str, Any]]:
        if self.repository is None or not query.strip():
            return []
        try:
            candidates = self.repository.search_evidence(query.strip(), limit)
        except Exception as exc:
            raise WorkflowError("evidence search query is invalid") from exc
        permitted: list[dict[str, Any]] = []
        for item in candidates:
            try:
                run = self.get_run(UUID(str(item["run_id"])))
                if run.run.status != "published" or run.evidence is None:
                    continue
                if str(run.evidence.bundle_artifact_id) != str(item["artifact_id"]):
                    continue
                permitted.append(item)
            except (ValueError, WorkflowError):
                continue
        return permitted

    def cancel_run(self, run_id: UUID) -> Run:
        state = self.get_run(run_id)
        if state.run.status not in {"queued", "running"}:
            raise WorkflowError("only queued or running runs can be cancelled")
        state.run = state.run.model_copy(
            update={"status": "cancelled", "stage": "cancelled", "failure_code": "CANCELLED_BY_USER"}
        )
        self._persist_run(state)
        return state.run

from __future__ import annotations

from pathlib import Path

import pytest
from concordia_contracts import DataCategory, ModalitySpec
from concordia_core import ConcordiaWorkflow
from concordia_storage import SQLiteIngestionRepository


def test_project_dataset_quality_and_artifact_survive_restart(tmp_path: Path) -> None:
    repository = SQLiteIngestionRepository(tmp_path / "metadata.sqlite3", tmp_path / "artifacts")
    first = ConcordiaWorkflow(repository)
    project = first.create_project("persisted", "restart test", DataCategory.SYNTHETIC_MULTIOMICS)
    modality = ModalitySpec(
        modality_id="rna", display_label="RNA", feature_namespace="gene", source_ref="fixture",
        unit_policy="declared", allowed_missingness="explicit_mask"
    )
    manifest, quality = first.register_dataset(
        project.project_id,
        "cohort.csv",
        b"sample_id,cohort,outcome,rna__gene_a\ns1,a,0,1\ns2,b,1,2\ns3,c,0,3\n",
        "fixture", "CC0", [modality], "text/csv",
    )
    first.acknowledge(manifest.dataset_id, [item.warning_id for item in quality.warnings], quality.digest)

    second = ConcordiaWorkflow(SQLiteIngestionRepository(tmp_path / "metadata.sqlite3", tmp_path / "artifacts"))
    assert project.project_id in second.projects
    restored = second.datasets[manifest.dataset_id]
    assert restored.manifest.normalized_sha256 == manifest.normalized_sha256
    assert restored.acknowledged is True
    assert restored.rows[1]["sample_id"] == "s2"


def test_restart_fails_closed_when_normalized_artifact_is_tampered(tmp_path: Path) -> None:
    repository = SQLiteIngestionRepository(tmp_path / "metadata.sqlite3", tmp_path / "artifacts")
    first = ConcordiaWorkflow(repository)
    project = first.create_project("tamper", "restart test", DataCategory.SYNTHETIC_MULTIOMICS)
    modality = ModalitySpec(
        modality_id="rna", display_label="RNA", feature_namespace="gene", source_ref="fixture",
        unit_policy="declared", allowed_missingness="explicit_mask"
    )
    manifest, _ = first.register_dataset(
        project.project_id, "cohort.csv", b"sample_id,cohort,outcome,rna__gene_a\ns1,a,0,1\ns2,b,1,2\ns3,c,0,3\n",
        "fixture", "CC0", [modality], "text/csv",
    )
    path = tmp_path / "artifacts" / f"{manifest.normalized_artifact_id}.bin"
    path.write_bytes(b"tampered")
    with pytest.raises(RuntimeError, match="digest verification"):
        ConcordiaWorkflow(SQLiteIngestionRepository(tmp_path / "metadata.sqlite3", tmp_path / "artifacts"))

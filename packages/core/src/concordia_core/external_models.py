"""Offline, fail-closed catalog for external biological foundation models.

This module does not execute external providers or convert perturbation studies
into Concordia's observational multi-omics cohorts. It exposes the task mismatch
and validates citation/provenance metadata for future Phase 4 evidence reports.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

ModelId = Literal["google/cellgemma-e4b", "nvidia/evo2-nim", "nvidia/boltz2-nim"]


class ExternalModelCapability(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    model_id: ModelId
    task: Literal["cell_perturbation_response", "dna_sequence_modeling", "structure_and_binding"]
    modality: str
    execution_available: Literal[False] = False
    eligible_for_observational_core: Literal[False] = False
    supported_use: Literal["external_reference_only"] = "external_reference_only"
    reason: str
    documentation_url: str


_CAPABILITIES: tuple[ExternalModelCapability, ...] = (
    ExternalModelCapability(
        model_id="google/cellgemma-e4b",
        task="cell_perturbation_response",
        modality="baseline gene expression plus intervention; dataset-specific decoder required",
        reason=(
            "Perturbation-conditioned gene-expression prediction is not an observational "
            "multi-omics cohort analysis. The model is not a general-purpose explanation LLM."
        ),
        documentation_url="https://gemma.ai/models/cellgemma/inference/",
    ),
    ExternalModelCapability(
        model_id="nvidia/evo2-nim",
        task="dna_sequence_modeling",
        modality="raw DNA sequence",
        reason=(
            "Raw sequence inputs and generation are excluded by ADR-0001. "
            "The NVIDIA NIM needs a separate, authorized execution environment."
        ),
        documentation_url="https://docs.nvidia.com/nim/bionemo/",
    ),
    ExternalModelCapability(
        model_id="nvidia/boltz2-nim",
        task="structure_and_binding",
        modality="protein/ligand molecular structures",
        reason=(
            "Protein structure and binding prediction are outside the observational "
            "cohort scope and must not be presented as multi-omics evidence."
        ),
        documentation_url="https://docs.nvidia.com/nim/bionemo/",
    ),
)


def external_model_capabilities() -> tuple[ExternalModelCapability, ...]:
    """Return immutable capability declarations; no network or inference calls."""
    return _CAPABILITIES


class ExternalBenchmarkCitation(BaseModel):
    """Public summary metadata only. No samples, sequences or interventions."""

    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)

    model_id: ModelId
    source_title: str = Field(min_length=1, max_length=240)
    source_url: str = Field(min_length=12, max_length=500, pattern=r"^https://")
    source_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    dataset_name: str = Field(min_length=1, max_length=120)
    metric_name: str = Field(min_length=1, max_length=120)
    metric_value: float
    metric_unit: str = Field(min_length=1, max_length=80)
    model_revision: str = Field(min_length=1, max_length=120)
    decoder_name: str | None = Field(default=None, max_length=120)
    evidence_kind: Literal["public_aggregate_benchmark"] = "public_aggregate_benchmark"

    @model_validator(mode="after")
    def require_decoder_identity(self) -> ExternalBenchmarkCitation:
        if self.model_id == "google/cellgemma-e4b" and not self.decoder_name:
            raise ValueError("CellGemma continuous-expression comparisons require decoder identity")
        return self


def reference_record(citation: ExternalBenchmarkCitation) -> dict[str, object]:
    """Create an explicitly non-executable and non-validated external reference.

    Never use this record as a Concordia result, training feature, evidence
    of cross-task model superiority, or publication-pass condition.
    """
    capability = next(cap for cap in _CAPABILITIES if cap.model_id == citation.model_id)
    return {
        "schema_version": "1.0",
        "status": "external_reference_only",
        "core_analysis_eligible": False,
        "inference_executed": False,
        "source_verified_independently": False,
        "task": capability.task,
        "reason": capability.reason,
        "citation": citation.model_dump(mode="json"),
    }

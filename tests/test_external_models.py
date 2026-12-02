"""Contract tests for optional external model citations; no provider calls."""

from __future__ import annotations

import pytest

from concordia_core.external_models import (
    ExternalBenchmarkCitation,
    external_model_capabilities,
    reference_record,
)
from pydantic import ValidationError


def _citation(**overrides: object) -> dict[str, object]:
    sample: dict[str, object] = {
        "model_id": "google/cellgemma-e4b",
        "source_title": "CellGemma model card",
        "source_url": "https://gemma.ai/models/cellgemma/model-card/",
        "source_sha256": "a" * 64,
        "dataset_name": "tahoe",
        "metric_name": "pearson_delta",
        "metric_value": 0.56,
        "metric_unit": "correlation",
        "model_revision": "published-model-card",
        "decoder_name": "tahoe",
    }
    sample.update(overrides)
    return sample


def test_all_provider_capabilities_fail_closed_and_do_not_execute() -> None:
    models = external_model_capabilities()
    assert {model.model_id for model in models} == {
        "google/cellgemma-e4b", "nvidia/evo2-nim", "nvidia/boltz2-nim"
    }
    for model in models:
        assert model.execution_available is False
        assert model.eligible_for_observational_core is False
        assert model.supported_use == "external_reference_only"


def test_cellgemma_citation_is_explicitly_external_not_scientifically_verified() -> None:
    record = reference_record(ExternalBenchmarkCitation.model_validate(_citation()))
    assert record["status"] == "external_reference_only"
    assert record["core_analysis_eligible"] is False
    assert record["inference_executed"] is False
    assert record["source_verified_independently"] is False


@pytest.mark.parametrize(
    "override",
    [
        {"decoder_name": None},
        {"source_sha256": "wrong"},
        {"source_url": "http://example.com/insecure"},
        {"metric_value": float("nan")},
        {"metric_value": float("inf")},
        {"evidence_kind": "raw_single_cell_data"},
        {"sample_rows": [{"sample_id": "s1"}]},
        {"model_id": "untrusted/arbitrary-model"},
    ],
)
def test_bad_or_out_of_scope_citations_are_rejected(override: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        ExternalBenchmarkCitation.model_validate(_citation(**override))


def test_bionemo_citation_stays_non_executable() -> None:
    citation = ExternalBenchmarkCitation.model_validate(
        _citation(model_id="nvidia/evo2-nim", decoder_name=None)
    )
    record = reference_record(citation)
    assert record["task"] == "dna_sequence_modeling"
    assert record["core_analysis_eligible"] is False

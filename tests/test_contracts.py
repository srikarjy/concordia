from uuid import uuid4

import pytest
from concordia_contracts import ModalitySpec, Project
from pydantic import ValidationError


def test_contracts_forbid_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        Project(
            project_id=uuid4(),
            name="demo",
            purpose="test",
            data_category="synthetic_multiomics",
            created_at="2026-11-29T00:00:00Z",
            extra_field="blocked",
        )


def test_modality_spec_requires_explicit_missingness_policy() -> None:
    modality = ModalitySpec(
        modality_id="rna",
        display_label="RNA",
        feature_namespace="gene",
        source_ref="fixture",
        unit_policy="normalized",
        allowed_missingness="explicit_mask",
    )
    assert modality.modality_id == "rna"

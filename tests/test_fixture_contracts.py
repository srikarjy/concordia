import json
from pathlib import Path

from concordia_contracts import ModalitySpec, Project


def test_checked_in_contract_fixtures_validate() -> None:
    root = Path(__file__).parent / "fixtures" / "contracts"
    project = Project.model_validate(json.loads((root / "project.json").read_text()))
    modality = ModalitySpec.model_validate(json.loads((root / "modality.json").read_text()))
    assert project.data_category.value == "synthetic_multiomics"
    assert modality.allowed_missingness == "explicit_mask"

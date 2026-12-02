from __future__ import annotations

from pathlib import Path
from uuid import UUID

from concordia_api.main import app
from concordia_core import ConcordiaWorkflow, run_frozen_evaluation
from concordia_core.credibility import run_credibility_checks
from concordia_core.evaluation import frozen_cases
from concordia_storage import SQLiteIngestionRepository
from fastapi.testclient import TestClient

from test_phase2_analysis import _setup


def test_published_run_exposes_independent_versioned_findings(tmp_path: Path) -> None:
    workflow, plan = _setup(tmp_path)
    workflow.approve_plan(plan.plan_id, plan.plan_hash)
    state = workflow.execute(plan.plan_id)
    assert state.run.status == "published"
    assert state.results
    assert state.findings
    assert all(item["check_id"].startswith("CRED-") for item in state.findings)
    assert all(item["check_version"] == "1" for item in state.findings)
    missing = next(item for item in state.findings if item["check_id"] == "CRED-MISSINGNESS-DISCLOSURE")
    assert missing["severity"] == "warning"
    assert "protein" not in missing["reason"]


def test_blocking_credibility_finding_suppresses_results(tmp_path: Path) -> None:
    workflow, plan = _setup(tmp_path)
    workflow.datasets[plan.dataset_id].manifest = workflow.datasets[plan.dataset_id].manifest.model_copy(
        update={"license": ""}
    )
    workflow.approve_plan(plan.plan_id, plan.plan_hash)
    state = workflow.execute(plan.plan_id)
    assert state.run.status == "blocked"
    assert state.run.failure_code == "CREDIBILITY_BLOCK"
    assert state.results == {}
    assert state.evidence is None
    assert any(item["check_id"] == "CRED-METADATA-COMPLETENESS" for item in state.findings)


def test_acknowledged_missingness_remains_a_warning_not_a_pass(tmp_path: Path) -> None:
    workflow, plan = _setup(tmp_path)
    assert workflow.datasets[plan.dataset_id].acknowledgement is not None
    workflow.approve_plan(plan.plan_id, plan.plan_hash)
    state = workflow.execute(plan.plan_id)
    finding = next(item for item in state.findings if item["check_id"] == "CRED-MISSINGNESS-DISCLOSURE")
    assert finding["severity"] == "warning"


def test_findings_and_blocked_state_survive_restart(tmp_path: Path) -> None:
    workflow, plan = _setup(tmp_path)
    workflow.datasets[plan.dataset_id].manifest = workflow.datasets[plan.dataset_id].manifest.model_copy(
        update={"license": ""}
    )
    workflow.approve_plan(plan.plan_id, plan.plan_hash)
    state = workflow.execute(plan.plan_id)
    reloaded = ConcordiaWorkflow(SQLiteIngestionRepository(tmp_path / "metadata.sqlite3", tmp_path / "artifacts"))
    recovered = reloaded.get_run(state.run.run_id)
    assert recovered.run.status == "blocked"
    assert recovered.results == {}
    assert recovered.findings[0]["check_id"] == "CRED-METADATA-COMPLETENESS"


def test_frozen_evaluation_has_separate_development_and_held_out_sets() -> None:
    development = run_frozen_evaluation("development")
    held_out = run_frozen_evaluation("held_out")
    assert development["protocol_id"] == "concordia-credibility-v1"
    assert development["fixture_set"] == "development"
    assert held_out["fixture_set"] == "held_out"
    assert development["missed_blocking_cases"] == 0
    assert held_out["missed_blocking_cases"] == 0
    assert development["false_positives"] == 0
    assert held_out["false_positives"] == 0
    development_ids = {item["case_id"] for item in frozen_cases("development")}
    held_out_ids = {item["case_id"] for item in frozen_cases("held_out")}
    assert development_ids.isdisjoint(held_out_ids)


def test_wrong_hash_incomplete_manifest_and_unavailable_rules_block() -> None:
    case = frozen_cases("development")[0]
    case["manifest"]["result_sha256"] = "f" * 64
    findings = run_credibility_checks(
        run_id=UUID(case["run_id"]),
        dataset_manifest=case["dataset_manifest"], quality=case["quality"], rows=case["rows"],
        plan=case["plan"], result=case["result"], manifest=case["manifest"],
        result_bytes=case["result_bytes"].encode(), available_rules=set(),
    )
    ids = {item["check_id"] for item in findings if item["severity"] == "block"}
    assert "CRED-RESULT-HASH" in ids
    assert "CRED-RULES-AVAILABLE" in ids


def test_evaluation_api_requires_operator_role_and_matches_contract() -> None:
    token = {"X-Concordia-Token": "local-dev-token"}
    with TestClient(app) as client:
        denied = client.post("/api/v1/evaluations", headers=token, json={"fixture_set": "development"})
        assert denied.status_code == 403
        response = client.post(
            "/api/v1/evaluations",
            headers={**token, "X-Concordia-Role": "operator"},
            json={"fixture_set": "held_out", "protocol_id": "concordia-credibility-v1"},
        )
        assert response.status_code == 200
        body = response.json()
        assert {
            "protocol_id", "protocol_version", "fixture_set", "precision", "recall",
            "false_positives", "missed_blocking_cases", "runtime_ms", "peak_memory_kb",
            "result_digest",
        }.issubset(body)
        assert body["fixture_set"] == "held_out"

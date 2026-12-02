from __future__ import annotations

import json
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any, TypeVar

import typer
from concordia_core.evidence import verify_evidence_bundle_file
from concordia_sdk import ConcordiaClient, ConcordiaError

app = typer.Typer(help="Concordia researcher workflow CLI", no_args_is_help=True)
projects_app = typer.Typer(help="Manage research projects", no_args_is_help=True)
datasets_app = typer.Typer(help="Inspect and ingest permitted datasets", no_args_is_help=True)
plans_app = typer.Typer(help="Create and approve immutable analysis plans", no_args_is_help=True)
runs_app = typer.Typer(help="Execute and inspect approved runs", no_args_is_help=True)
evidence_app = typer.Typer(help="Export and verify evidence", no_args_is_help=True)
app.add_typer(projects_app, name="projects")
app.add_typer(datasets_app, name="datasets")
app.add_typer(plans_app, name="plans")
app.add_typer(runs_app, name="runs")
app.add_typer(evidence_app, name="evidence")
T = TypeVar("T")


def make_client() -> ConcordiaClient:
    return ConcordiaClient(os.environ.get("CONCORDIA_API_URL", "http://127.0.0.1:8000"), os.environ.get("CONCORDIA_LOCAL_TOKEN", "local-dev-token"), timeout=float(os.environ.get("CONCORDIA_TIMEOUT", "10")))


def emit(value: Any, as_json: bool) -> None:
    if as_json:
        typer.echo(json.dumps(value.model_dump(mode="json") if hasattr(value, "model_dump") else value, indent=2, sort_keys=True, default=str))
    elif isinstance(value, list):
        for item in value:
            typer.echo(str(item))
    else:
        typer.echo(value.model_dump_json(indent=2) if hasattr(value, "model_dump_json") else str(value))


def confirm_change(yes: bool) -> None:
    if not yes:
        typer.confirm("This action changes Concordia state. Continue?", abort=True)


def run_command(action: Callable[[], T]) -> T:  # noqa: UP047
    try:
        return action()
    except ConcordiaError as exc:
        typer.echo(f"{exc.code}: {exc}", err=True)
        raise typer.Exit(code=2) from exc
    except (ValueError, OSError) as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(code=2) from exc


@app.command()
def capabilities(json_output: bool = typer.Option(False, "--json", help="Emit JSON")) -> None:
    with make_client() as client:
        emit(run_command(client.capabilities), json_output)


@projects_app.command("list")
def projects_list(json_output: bool = typer.Option(False, "--json")) -> None:
    with make_client() as client:
        emit(run_command(client.list_projects), json_output)


@projects_app.command("create")
def projects_create(name: str, purpose: str, data_category: str = "synthetic_multiomics", yes: bool = typer.Option(False, "--yes"), json_output: bool = typer.Option(False, "--json")) -> None:
    confirm_change(yes)
    with make_client() as client:
        emit(run_command(lambda: client.create_project(name, purpose, data_category)), json_output)


@datasets_app.command("upload")
def datasets_upload(project_id: str, path: Path, modalities: str = typer.Option(..., help="Comma-separated modality IDs"), source_label: str = "local", license_name: str = "user-declared", yes: bool = typer.Option(False, "--yes"), json_output: bool = typer.Option(False, "--json")) -> None:
    confirm_change(yes)
    specs = [{"modality_id": item.strip(), "display_label": item.strip().upper(), "feature_namespace": f"{item.strip()}_feature", "source_ref": source_label, "unit_policy": "declared_by_user", "allowed_missingness": "explicit_mask"} for item in modalities.split(",") if item.strip()]
    with make_client() as client:
        emit(run_command(lambda: client.upload_dataset(project_id, path, specs, source_label=source_label, license_name=license_name)), json_output)


@datasets_app.command("list")
def datasets_list(project_id: str, json_output: bool = typer.Option(False, "--json")) -> None:
    with make_client() as client:
        emit(run_command(lambda: client.list_datasets(project_id)), json_output)


@datasets_app.command("quality")
def datasets_quality(dataset_id: str, json_output: bool = typer.Option(False, "--json")) -> None:
    with make_client() as client:
        emit(run_command(lambda: client.quality(dataset_id)), json_output)


@datasets_app.command("acknowledge")
def datasets_acknowledge(dataset_id: str, digest: str, warning_id: list[str] = typer.Option([], "--warning-id"), yes: bool = typer.Option(False, "--yes"), json_output: bool = typer.Option(False, "--json")) -> None:  # noqa: B008
    confirm_change(yes)
    with make_client() as client:
        emit(run_command(lambda: client.acknowledge(dataset_id, digest, warning_id)), json_output)


@plans_app.command("create")
def plans_create(dataset_id: str, acknowledgement_id: str, modalities: str = typer.Option(..., help="Comma-separated modality IDs"), operation_id: str = "modality_adaptive_gated_linear_v1", yes: bool = typer.Option(False, "--yes"), json_output: bool = typer.Option(False, "--json")) -> None:
    confirm_change(yes)
    with make_client() as client:
        emit(run_command(lambda: client.create_plan(dataset_id=dataset_id, quality_acknowledgement_id=acknowledgement_id, modality_ids=[item.strip() for item in modalities.split(",") if item.strip()], operation_id=operation_id)), json_output)


@plans_app.command("show")
def plans_show(plan_id: str, json_output: bool = typer.Option(False, "--json")) -> None:
    with make_client() as client:
        emit(run_command(lambda: client.get_plan(plan_id)), json_output)


@plans_app.command("approve")
def plans_approve(plan_id: str, plan_hash: str, yes: bool = typer.Option(False, "--yes"), json_output: bool = typer.Option(False, "--json")) -> None:
    confirm_change(yes)
    with make_client() as client:
        emit(run_command(lambda: client.approve_plan(plan_id, plan_hash)), json_output)


@runs_app.command("start")
def runs_start(plan_id: str, idempotency_key: str | None = None, yes: bool = typer.Option(False, "--yes"), json_output: bool = typer.Option(False, "--json")) -> None:
    confirm_change(yes)
    with make_client() as client:
        emit(run_command(lambda: client.start_run(plan_id, idempotency_key=idempotency_key)), json_output)


@runs_app.command("list")
def runs_list(project_id: str, json_output: bool = typer.Option(False, "--json")) -> None:
    with make_client() as client:
        emit(run_command(lambda: client.list_runs(project_id)), json_output)


@runs_app.command("status")
def runs_status(run_id: str, json_output: bool = typer.Option(False, "--json")) -> None:
    with make_client() as client:
        emit(run_command(lambda: client.run_status(run_id)), json_output)


@runs_app.command("cancel")
def runs_cancel(run_id: str, yes: bool = typer.Option(False, "--yes"), json_output: bool = typer.Option(False, "--json")) -> None:
    confirm_change(yes)
    with make_client() as client:
        emit(run_command(lambda: client.cancel_run(run_id)), json_output)


@runs_app.command("results")
def runs_results(run_id: str, json_output: bool = typer.Option(False, "--json")) -> None:
    with make_client() as client:
        emit(run_command(lambda: client.results(run_id)), json_output)


@runs_app.command("findings")
def runs_findings(run_id: str, json_output: bool = typer.Option(False, "--json")) -> None:
    with make_client() as client:
        emit(run_command(lambda: client.findings(run_id)), json_output)


@evidence_app.command("export")
def evidence_export(run_id: str, output: Path = typer.Option(..., "--output", "-o"), yes: bool = typer.Option(False, "--yes"), json_output: bool = typer.Option(False, "--json")) -> None:  # noqa: B008
    confirm_change(yes)
    with make_client() as client:
        result = run_command(lambda: client.export_evidence_bundle(run_id, output))
    emit({"path": str(result)}, json_output)


@evidence_app.command("verify")
def evidence_verify(bundle: Path, artifact_root: Path | None = typer.Option(None, "--artifact-root"), json_output: bool = typer.Option(False, "--json")) -> None:  # noqa: B008
    result = run_command(lambda: verify_evidence_bundle_file(bundle, artifact_root))
    emit(result, json_output)


if __name__ == "__main__":
    app()

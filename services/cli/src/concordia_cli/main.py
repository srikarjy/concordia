from __future__ import annotations

import os
from pathlib import Path

import typer
from concordia_sdk import ConcordiaClient

app = typer.Typer(help="Concordia local scientist workflow CLI")


def client() -> ConcordiaClient:
    return ConcordiaClient(os.environ.get("CONCORDIA_API_URL", "http://127.0.0.1:8000"), os.environ.get("CONCORDIA_LOCAL_TOKEN", "local-dev-token"))


@app.command()
def capabilities() -> None:
    typer.echo(client().capabilities())


@app.command("list-projects")
def list_projects() -> None:
    typer.echo(client().list_projects())


@app.command()
def create_project(name: str, purpose: str, data_category: str = "synthetic_multiomics") -> None:
    typer.echo(client().create_project(name, purpose, data_category))


@app.command()
def report(run_id: str, output: Path | None = None) -> None:
    text = client().report(run_id)
    if output:
        output.write_text(text)
    else:
        typer.echo(text)


if __name__ == "__main__":
    app()

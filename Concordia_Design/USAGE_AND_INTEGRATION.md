# Product scope, user guide and AI integration

Concordia is a local research workbench. The web UI, Python SDK, CLI, and read-only MCP server call the same authenticated FastAPI contracts; the backend remains authoritative for scientific state and evidence.

## Three user journeys

| User | Starting point | Workflow | Outcome |
|---|---|---|---|
| Scientist | licensed non-sensitive derived multi-omics cohort/sample or aggregate results from an observational study | import → verify quality → approve descriptive/mask-aware plan → review uncertainty and credibility findings → export | transparent research evidence report |
| PhD student | a retrospective research question and eligible summary dataset | register assumptions, run versioned analysis, inspect limitations, compare permitted descriptive summaries, archive artifact | reproducible thesis/paper supplementary material |
| Student | supplied synthetic example and tutorial | follow guided workflow, inspect missingness and uncertainty, compare output to hand calculation | learn reproducibility and cautious interpretation |

## Guided local steps

1. Install via release instructions and start the app on loopback. Start with included synthetic example.
2. Create a project, document question and license, select scope category and import a derived multi-omics CSV or Parquet table; aggregate tables remain supported where appropriate.
3. Read quality report, address blocking issues, acknowledge warnings explicitly.
4. Select a supported descriptive method; review data, units, assumptions, missingness and frozen plan; approve.
5. Run on CPU. Inspect progress and any failure reason. Never treat failed or incomplete runs as results.
6. Review chart, denominator, uncertainty, findings, evidence IDs and provenance. Interpret only within stated assumptions.
7. Export report and bundle; keep manifest and input digest alongside research record. No causal or clinical conclusions.

## Python SDK and CLI

The SDK is available as `concordia_sdk.ConcordiaClient` and supports context-manager cleanup, bounded timeouts, typed contract responses, stable exception classes, and GET-only retries. A minimal read-only call is:

```python
from concordia_sdk import ConcordiaClient

with ConcordiaClient() as concordia:
    for project in concordia.list_projects():
        print(project.project_id, project.name)
```

The CLI uses the same client and local token environment:

```bash
export CONCORDIA_API_URL=http://127.0.0.1:8000
export CONCORDIA_LOCAL_TOKEN=local-dev-token
concordia projects list --json
concordia datasets quality DATASET_ID --json
concordia runs status RUN_ID --json
concordia evidence verify bundle.json --artifact-root .concordia/artifacts
```

State-changing commands require confirmation, or `--yes` in a deliberately noninteractive local workflow. No CLI command computes statistics or bypasses approval.

## Claude and ChatGPT

The same read-only MCP server exposes authorized summaries to both. A local Claude client launches `concordia-mcp` using stdio; use an installed SDK/client version and verify capability discovery. Claude Code can register a local MCP server using its documented `claude mcp add` interface; verify exact arguments against installed `claude mcp add --help`. Claude Desktop may be configured using its supported local MCP configuration. Supply scoped project access through a secure credential mechanism; never paste secrets into prompts. Test `get_run_status` and `get_report_summary` with synthetic runs before use.

For ChatGPT, a compatible hosted custom MCP connection requires HTTPS and configured authentication; eligibility depends on subscription and workspace settings. Follow [OpenAI’s custom MCP connection instructions](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt). Do not claim that a Plus account or localhost connector necessarily supports this setup. Where native custom MCP is unavailable, export the permitted report for upload into chat, or use the separately authorized application/API integration. Never expose local data through a public unauthenticated tunnel.

MCP uses the installed FastMCP stdio transport for local clients. The registered read-only tools are `get_capabilities`, `list_projects`, `list_datasets`, `get_dataset_quality`, `list_analysis_runs`, `get_run_status`, `get_run_results`, `get_run_findings`, `get_run_manifest`, `get_evidence_summary`, `search_evidence`, and `get_report_summary`. Clients receive only API-authorized evidence and cannot start compute or change plans. Tool schemas are tested locally; a tool error should be explained, not bypassed.

Run the local server with:

```bash
CONCORDIA_API_URL=http://127.0.0.1:8000 \
CONCORDIA_LOCAL_TOKEN=local-dev-token \
uv run python -m concordia_mcp.server
```

Claude Code/Desktop configuration is local-client specific and should use the installed client’s documented MCP registration command/configuration. ChatGPT custom MCP requires an HTTPS endpoint and account/workspace eligibility; Concordia does not claim localhost or Plus-plan support. If that connection is unavailable, use the deterministic report or SDK/CLI export instead.

### Example user prompts

- Summarize the observed results and cite each claim by evidence ID. Include limitations.
- Which quality warnings remain and what source artifact supports them?
- Explain what this uncertainty interval means and why it does not show causation.
- Help me draft the reproducibility section from the run manifest; do not add facts.

### What AI contributes

Claude or ChatGPT can help explain error messages, interpret evidence cautiously, formulate follow-up data-quality questions and draft documentation. Concordia's statistics, provenance and scope gates remain authoritative. The model cannot invent missing values, silently choose methods, mutate data, execute code, design biological experiments, or replace human review.

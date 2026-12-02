# Product scope, user guide and AI integration

Concordia is a proposed local research workbench; commands and screens in this guide are target interfaces, not already implemented functionality.

## Three user journeys

| User | Starting point | Workflow | Outcome |
|---|---|---|---|
| Scientist | licensed non-sensitive derived multi-omics cohort/sample or aggregate results from an observational study | import → verify quality → approve descriptive/mask-aware plan → review uncertainty and credibility findings → export | transparent research evidence report |
| PhD student | a retrospective research question and eligible summary dataset | register assumptions, run versioned analysis, inspect limitations, compare permitted descriptive summaries, archive artifact | reproducible thesis/paper supplementary material |
| Student | supplied synthetic example and tutorial | follow guided workflow, inspect missingness and uncertainty, compare output to hand calculation | learn reproducibility and cautious interpretation |

## Guided local steps (target)

1. Install via release instructions and start the app on loopback. Start with included synthetic example.
2. Create a project, document question and license, select scope category and import a derived multi-omics CSV or Parquet table; aggregate tables remain supported where appropriate.
3. Read quality report, address blocking issues, acknowledge warnings explicitly.
4. Select a supported descriptive method; review data, units, assumptions, missingness and frozen plan; approve.
5. Run on CPU. Inspect progress and any failure reason. Never treat failed or incomplete runs as results.
6. Review chart, denominator, uncertainty, findings, evidence IDs and provenance. Interpret only within stated assumptions.
7. Export report and bundle; keep manifest and input digest alongside research record. No causal or clinical conclusions.

## Claude and ChatGPT

The same read-only MCP server exposes authorized summaries to both. A local Claude client launches `concordia-mcp` using stdio; use an installed SDK/client version and verify capability discovery. Claude Code can register a local MCP server using its documented `claude mcp add` interface; verify exact arguments against installed `claude mcp add --help`. Claude Desktop may be configured using its supported local MCP configuration. Supply scoped project access through a secure credential mechanism; never paste secrets into prompts. Test `get_run_status` and `get_report_summary` with synthetic runs before use.

For ChatGPT, a compatible hosted custom MCP connection requires HTTPS and configured authentication; eligibility depends on subscription and workspace settings. Follow [OpenAI’s custom MCP connection instructions](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt). Do not claim that a Plus account or localhost connector necessarily supports this setup. Where native custom MCP is unavailable, export the permitted report for upload into chat, or use the separately authorized application/API integration. Never expose local data through a public unauthenticated tunnel.

MCP uses supported negotiated stdio/Streamable HTTP protocol versions; check [the protocol specification](https://modelcontextprotocol.io/specification/). Clients receive only evidence summaries and cannot start compute or change plans. Tool schemas are identical across client adapters. A tool error should be explained, not bypassed.

### Example user prompts

- Summarize the observed results and cite each claim by evidence ID. Include limitations.
- Which quality warnings remain and what source artifact supports them?
- Explain what this uncertainty interval means and why it does not show causation.
- Help me draft the reproducibility section from the run manifest; do not add facts.

### What AI contributes

Claude or ChatGPT can help explain error messages, interpret evidence cautiously, formulate follow-up data-quality questions and draft documentation. Concordia's statistics, provenance and scope gates remain authoritative. The model cannot invent missing values, silently choose methods, mutate data, execute code, design biological experiments, or replace human review.

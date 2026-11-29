# Phase 6 — CLI and MCP integration

**Entry:** published API contracts and evidence bundles. **Exit:** approved clients retrieve the same evidence without direct data-store access.

1. Implement `concordia` CLI for project owner local flows: capabilities, validate, plan preview, approved run, status, report, export. All actions pass canonical backend policies; CLI is not a privileged bypass.
2. Add read-only MCP facade using official Python MCP SDK or FastMCP after compatibility verification. Tools: `list_projects`, `get_dataset_quality`, `get_run_status`, `get_run_findings`, `search_evidence`, `get_report_summary`. Do not expose arbitrary query/SQL, file read, execution, write tools or run initiation to LLM clients.
3. Implement server tool schemas with project-scoped access and output byte limits. For local Claude clients use stdio; hosted eligible clients use Streamable HTTP and negotiated protocol version with separately configured authentication.
4. Test tool discovery, invalid IDs, scope denial, revoked token, malformed arguments, untrusted evidence, output truncation, and client-version compatibility. All tools return stable IDs, units and limitations.
5. Document Claude Code, Claude Desktop, ChatGPT custom-MCP eligibility and API/export fallbacks. Do not assume every subscription permits custom MCP; test on actual target account before claiming support.

**Stack:** Typer, HTTPX, Python MCP SDK/FastMCP, OAuth-compatible authorization gateway for remote, FastAPI API client. stdio JSON-RPC local; HTTPS Streamable HTTP remote; API is authoritative; no database port exposed. No public unauthenticated endpoint.

**Handoff:** Phase 7 validates local and tested remote adapters against identical evidence fixtures; unsupported client integrations remain clearly labeled.

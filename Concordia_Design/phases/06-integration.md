# Phase 6 — CLI and MCP integration

**Entry:** published API contracts and evidence bundles. **Exit:** approved clients retrieve the same evidence without direct data-store access.

1. Implement `concordia` CLI for project owner local flows: capabilities, projects, datasets, plans, runs, report, export and offline verification. All actions pass canonical backend policies; CLI is not a privileged bypass.
2. Add read-only MCP facade using the installed FastMCP SDK. Tools expose project, dataset quality, run, findings, evidence and report summaries. Do not expose arbitrary query/SQL, file read, execution, write tools or run initiation to LLM clients.
3. Implement server tool schemas with project-scoped access and output byte limits. For local Claude clients use stdio; hosted eligible clients use Streamable HTTP and negotiated protocol version with separately configured authentication.
4. Test tool discovery, invalid IDs, scope denial, revoked token, malformed arguments, untrusted evidence, output truncation, and client-version compatibility. All tools return stable IDs, units and limitations.
5. Document Claude Code, Claude Desktop, ChatGPT custom-MCP eligibility and API/export fallbacks. This repository verifies local protocol registration; hosted client eligibility remains account- and configuration-dependent.

**Stack:** Typer, HTTPX, Python MCP SDK/FastMCP, OAuth-compatible authorization gateway for remote, FastAPI API client. stdio JSON-RPC local; HTTPS Streamable HTTP remote; API is authoritative; no database port exposed. No public unauthenticated endpoint.

**Phase 6 status:** local SDK, CLI, and read-only MCP adapters are implemented against the canonical API. A local MCP protocol harness and synthetic cross-client evidence replay are required release evidence; remote hosted MCP clients are not claimed.

**Handoff:** Phase 7 validates local and tested remote adapters against identical evidence fixtures; unsupported client integrations remain clearly labeled.

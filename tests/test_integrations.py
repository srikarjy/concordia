from concordia_mcp.server import mcp


def test_read_only_mcp_tools_are_registered() -> None:
    names = {tool.name for tool in mcp._tool_manager.list_tools()}
    assert names == {
        "get_capabilities",
        "list_projects",
        "list_datasets",
        "get_dataset_quality",
        "list_analysis_runs",
        "get_run_status",
        "get_run_results",
        "get_run_findings",
        "get_run_manifest",
        "get_evidence_summary",
        "search_evidence",
        "get_report_summary",
    }

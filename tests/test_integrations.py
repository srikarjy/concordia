from concordia_mcp.server import mcp


def test_read_only_mcp_tools_are_registered() -> None:
    names = {tool.name for tool in mcp._tool_manager.list_tools()}
    assert names == {"list_projects", "get_run_status", "get_run_findings", "get_report_summary"}

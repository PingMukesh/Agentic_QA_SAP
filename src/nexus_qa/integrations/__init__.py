"""External integrations for Jira/Xray and Playwright MCP."""

from nexus_qa.integrations.playwright_mcp import PlaywrightMCPBridge
from nexus_qa.integrations.xray_jira import XrayJiraExporter

__all__ = ["PlaywrightMCPBridge", "XrayJiraExporter"]

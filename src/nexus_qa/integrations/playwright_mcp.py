"""Playwright MCP (Model Context Protocol) descriptor and snapshot bridge."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class PlaywrightMCPBridge:
    """Loads @playwright/mcp config and builds MCP tool-call payloads for browser agents."""

    def __init__(self, config_path: Path) -> None:
        self.config_path = config_path

    def load_server_config(self) -> dict[str, Any]:
        if not self.config_path.exists():
            return {}
        return json.loads(self.config_path.read_text(encoding="utf-8"))

    @staticmethod
    def build_navigation_request(url: str) -> dict[str, Any]:
        return {"tool": "browser_navigate", "arguments": {"url": url}}

    @staticmethod
    def build_snapshot_request() -> dict[str, Any]:
        return {"tool": "browser_snapshot", "arguments": {}}

    @staticmethod
    def build_click_request(element_desc: str, ref: str) -> dict[str, Any]:
        return {"tool": "browser_click", "arguments": {"element": element_desc, "ref": ref}}

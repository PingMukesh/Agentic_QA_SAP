"""SAP Application MCP Server exposing OData CSRF/API calls and Fiori UI5 self-healing."""

from __future__ import annotations

import os
from typing import Any

from nexus_qa.adapters.api_adapter import APIAdapter
from nexus_qa.healing.self_healer import SelfHealingEngine
from nexus_qa.mcp_servers.base_mcp import BaseMCPServer, MCPTool


def build_sap_mcp_server(odata_base_url: str | None = None) -> BaseMCPServer:
    """Create an SAP MCP server for OData gateway validation and Fiori locator healing."""
    base_url = odata_base_url or os.getenv(
        "SAP_ODATA_BASE_URL",
        "http://127.0.0.1:8765/sap/opu/odata/sap/API_SALES_ORDER_SRV",
    )
    odata_client = APIAdapter(base_url=base_url)
    healer = SelfHealingEngine()
    server = BaseMCPServer(server_name="sap-mcp")

    def fetch_csrf(args: dict[str, Any]) -> dict[str, Any]:
        token = odata_client.fetch_odata_csrf_token(args.get("service_path", "/"))
        return {"csrf_token": token, "obtained": bool(token)}

    def odata_request(args: dict[str, Any]) -> dict[str, Any]:
        resp = odata_client.request(
            method=args["method"],
            path=args["path"],
            json_body=args.get("json_body"),
            params=args.get("params"),
            expected_status=args.get("expected_status"),
        )
        return {
            "status_code": resp.status_code,
            "latency_ms": resp.latency_ms,
            "body": resp.body,
        }

    def heal_fiori_selector(args: dict[str, Any]) -> dict[str, Any]:
        match = healer.find_best_match(
            broken_selector=args["broken_selector"],
            html=args["html"],
            intent_hint=args.get("intent_hint", ""),
        )
        if match is None:
            return {"healed": False, "selector": None, "confidence": 0.0}
        return {
            "healed": True,
            "selector": match.selector,
            "confidence": match.confidence,
            "strategy": match.strategy,
        }

    server.register_tool(
        MCPTool(
            name="sap_odata_fetch_csrf",
            description="Fetch x-csrf-token from an SAP Gateway OData service.",
            input_schema={
                "type": "object",
                "properties": {"service_path": {"type": "string"}},
            },
            handler=fetch_csrf,
        )
    )
    server.register_tool(
        MCPTool(
            name="sap_odata_request",
            description="Execute a REST/OData request against an SAP Gateway service.",
            input_schema={
                "type": "object",
                "properties": {
                    "method": {"type": "string"},
                    "path": {"type": "string"},
                    "json_body": {"type": "object"},
                    "expected_status": {"type": "integer"},
                },
                "required": ["method", "path"],
            },
            handler=odata_request,
        )
    )
    server.register_tool(
        MCPTool(
            name="sap_fiori_heal_selector",
            description=(
                "Find a resilient replacement Playwright locator for a broken SAP UI5 selector."
            ),
            input_schema={
                "type": "object",
                "properties": {
                    "broken_selector": {"type": "string"},
                    "html": {"type": "string"},
                    "intent_hint": {"type": "string"},
                },
                "required": ["broken_selector", "html"],
            },
            handler=heal_fiori_selector,
        )
    )
    return server


if __name__ == "__main__":
    build_sap_mcp_server().serve_stdio()

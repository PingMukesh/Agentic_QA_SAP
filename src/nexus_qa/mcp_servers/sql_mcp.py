"""SQL MCP Server exposing parameterized queries, schema introspection, and row assertions."""

from __future__ import annotations

import os
from typing import Any

from nexus_qa.adapters.sql_adapter import SQLAdapter
from nexus_qa.mcp_servers.base_mcp import BaseMCPServer, MCPTool


def build_sql_mcp_server(adapter: SQLAdapter | None = None) -> BaseMCPServer:
    """Create a SQL MCP server supporting SQLite, PostgreSQL, and Azure SQL."""
    sql_adapter = adapter or SQLAdapter(
        os.getenv("SQL_DATABASE_URL", "sqlite:///./testbed_mcp.db")
    )
    server = BaseMCPServer(server_name="sql-mcp")

    def run_query(args: dict[str, Any]) -> dict[str, Any]:
        rows = sql_adapter.fetch_all(args["sql"], args.get("params"))
        return {"row_count": len(rows), "rows": rows}

    def inspect_schema(args: dict[str, Any]) -> dict[str, Any]:
        cols = sql_adapter.get_table_columns(args["table"])
        return {"table": args["table"], "columns": cols}

    def assert_row(args: dict[str, Any]) -> dict[str, Any]:
        row = sql_adapter.assert_row_exists(
            table=args["table"],
            where_col=args["where_col"],
            where_val=args["where_val"],
            expected_fields=args.get("expected_fields"),
        )
        return {"verified": True, "row": row}

    server.register_tool(
        MCPTool(
            name="sql_query",
            description="Execute a parameterized SELECT query and return rows.",
            input_schema={
                "type": "object",
                "properties": {
                    "sql": {"type": "string"},
                    "params": {"type": "object"},
                },
                "required": ["sql"],
            },
            handler=run_query,
        )
    )
    server.register_tool(
        MCPTool(
            name="sql_inspect_schema",
            description="Inspect column names of a SQL table for schema drift checks.",
            input_schema={
                "type": "object",
                "properties": {"table": {"type": "string"}},
                "required": ["table"],
            },
            handler=inspect_schema,
        )
    )
    server.register_tool(
        MCPTool(
            name="sql_assert_row",
            description="Assert that a SQL row exists and matches expected field values.",
            input_schema={
                "type": "object",
                "properties": {
                    "table": {"type": "string"},
                    "where_col": {"type": "string"},
                    "where_val": {},
                    "expected_fields": {"type": "object"},
                },
                "required": ["table", "where_col", "where_val"],
            },
            handler=assert_row,
        )
    )
    return server


if __name__ == "__main__":
    build_sql_mcp_server().serve_stdio()

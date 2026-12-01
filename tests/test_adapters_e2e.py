"""E2E domain adapter and MCP Server tests (Playwright, Kafka, SQL, SAP, Git)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from nexus_qa.adapters.api_adapter import APIAdapter
from nexus_qa.data.factory import TestDataFactory
from nexus_qa.integrations.playwright_mcp import PlaywrightMCPBridge
from nexus_qa.mcp_servers.kafka_mcp import build_kafka_mcp_server
from nexus_qa.mcp_servers.sap_mcp import build_sap_mcp_server
from nexus_qa.mcp_servers.sql_mcp import build_sql_mcp_server
from testbed.local_app import FIORI_HTML_DRIFTED


def test_api_kafka_sql_e2e_flow(testbed_context: dict) -> None:
    api: APIAdapter = testbed_context["api"]
    kafka = testbed_context["kafka"]
    sql = testbed_context["sql"]

    payload = TestDataFactory.sales_order_payload(quantity=3, unit_price=50.0)
    resp = api.request(
        "POST",
        "/orders",
        json_body=payload,
        expected_status=201,
        max_latency_ms=2000.0,
        required_keys=["order_ref", "total_amount", "status"],
    )
    assert resp.body["total_amount"] == 150.0

    rec = kafka.wait_for_event(
        "sap.orders.created",
        predicate_key="data.order_ref",
        predicate_value=payload["order_ref"],
        required_schema_keys=["event_id", "event_type", "source", "data"],
    )
    assert rec.value["data"]["total_amount"] == 150.0

    row = sql.assert_row_exists(
        "sales_orders",
        "order_ref",
        payload["order_ref"],
        {"status": "CREATED", "total_amount": 150.0},
    )
    assert "order_ref" in sql.get_table_columns("sales_orders")
    assert row["quantity"] == 3


def test_sap_odata_csrf_and_negative_validation(testbed_server: dict) -> None:
    odata_api = APIAdapter(f"{testbed_server['base_url']}/sap/opu/odata/sap/API_SALES_ORDER_SRV")
    try:
        token = odata_api.fetch_odata_csrf_token("/")
        assert token == "sap-csrf-token-valid"
    finally:
        odata_api.close()

    rest_api = APIAdapter(f"{testbed_server['base_url']}/api")
    try:
        with pytest.raises(AssertionError, match="expected HTTP 201"):
            rest_api.request(
                "POST",
                "/orders",
                json_body={
                    "order_ref": "SO-BAD",
                    "customer_id": "",
                    "material": "M1",
                    "quantity": 0,
                },
                expected_status=201,
            )
    finally:
        rest_api.close()


def test_unified_mcp_config_and_servers(testbed_context: dict) -> None:
    # 1. Verify unified mcp_config.json defines all 4 MCP servers
    bridge = PlaywrightMCPBridge(Path("mcp/mcp_config.json"))
    cfg = bridge.load_server_config()
    servers = cfg["mcpServers"]
    assert {"playwright", "kafka", "sql", "sap"}.issubset(servers.keys())

    # 2. Verify Kafka MCP server tools over JSON-RPC 2.0
    kafka_mcp = build_kafka_mcp_server(adapter=testbed_context["kafka"])
    tools_resp = kafka_mcp.handle_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    tool_names = {t["name"] for t in tools_resp["result"]["tools"]}
    assert {"kafka_publish_event", "kafka_consume_events", "kafka_assert_event"} == tool_names

    pub = kafka_mcp.handle_request(
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "kafka_publish_event",
                "arguments": {
                    "topic": "sap.orders.mcp",
                    "key": "SO-MCP-1",
                    "payload": {"order_ref": "SO-MCP-1", "status": "CREATED"},
                },
            },
        }
    )
    assert pub["result"]["isError"] is False
    assert json.loads(pub["result"]["content"][0]["text"])["status"] == "published"

    # 3. Verify SQL MCP server schema introspection & query tools
    sql_mcp = build_sql_mcp_server(adapter=testbed_context["sql"])
    schema_resp = sql_mcp.handle_request(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "sql_inspect_schema", "arguments": {"table": "sales_orders"}},
        }
    )
    cols = json.loads(schema_resp["result"]["content"][0]["text"])["columns"]
    assert "order_ref" in cols

    # 4. Verify SAP MCP server OData CSRF & Fiori self-healing tools
    sap_mcp = build_sap_mcp_server(
        odata_base_url=f"{testbed_context['base_url']}/sap/opu/odata/sap/API_SALES_ORDER_SRV"
    )
    csrf_resp = sap_mcp.handle_request(
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "sap_odata_fetch_csrf", "arguments": {"service_path": "/"}},
        }
    )
    assert json.loads(csrf_resp["result"]["content"][0]["text"])["csrf_token"] == (
        "sap-csrf-token-valid"
    )

    heal_resp = sap_mcp.handle_request(
        {
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {
                "name": "sap_fiori_heal_selector",
                "arguments": {
                    "broken_selector": "[data-sap-ui='createOrderBtn']",
                    "html": FIORI_HTML_DRIFTED,
                    "intent_hint": "Create Sales Order",
                },
            },
        }
    )
    heal_data = json.loads(heal_resp["result"]["content"][0]["text"])
    assert heal_data["healed"] is True
    assert "submitSalesOrderAction" in heal_data["selector"]

"""Embedded FastAPI testbed simulating SAP Fiori, OData, REST API, Kafka events, and SQLite."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Header, HTTPException, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from nexus_qa.adapters.kafka_adapter import KafkaAdapter, LocalKafkaBroker
from nexus_qa.adapters.sql_adapter import SQLAdapter
from nexus_qa.data.factory import TestDataFactory

FIORI_HTML_V1 = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>SAP Fiori - Manage Sales Orders</title></head>
<body class="sapUiBody">
  <h1>Manage Sales Orders (S/4HANA Fiori)</h1>
  <form id="salesOrderForm">
    <input id="__input0" data-sap-ui="customerInput"
      aria-label="Customer ID" placeholder="Customer ID" />
    <input id="__input1" data-sap-ui="materialInput"
      aria-label="Material" placeholder="Material" />
    <input id="__input2" data-sap-ui="quantityInput"
      aria-label="Quantity" type="number" value="1" />
    <button type="button" id="__button0" data-sap-ui="createOrderBtn"
      aria-label="Create Sales Order" onclick="submitOrder()">Create Sales Order</button>
  </form>
  <div id="__banner0" role="status" data-sap-ui="orderStatusBanner">READY</div>
  <script>
    async function submitOrder() {
      const customer_id = document.querySelector("[data-sap-ui='customerInput']").value;
      const material = document.querySelector("[data-sap-ui='materialInput']").value;
      const qtySel = "[data-sap-ui='quantityInput']";
      const quantity = parseInt(document.querySelector(qtySel).value || "0", 10);
      const order_ref = "SO-" + Math.random().toString(16).slice(2, 10).toUpperCase();
      const resp = await fetch("/api/orders", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({order_ref, customer_id, material, quantity, unit_price: 100.0})
      });
      const body = await resp.json();
      const banner = document.querySelector("[data-sap-ui='orderStatusBanner']");
      const msg = resp.ok ? ("CREATED " + body.order_ref) : ("ERROR " + JSON.stringify(body));
      banner.textContent = msg;
    }
  </script>
</body>
</html>"""

# Simulates SAP Fiori UI5 upgrade where data-sap-ui IDs changed, breaking old locators!
FIORI_HTML_DRIFTED = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>SAP Fiori - Manage Sales Orders v2</title></head>
<body class="sapUiBody">
  <h1>Manage Sales Orders (S/4HANA Fiori v2)</h1>
  <form id="salesOrderFormV2">
    <input id="__field_cust_99" data-sap-ui="customerFieldV2"
      aria-label="Customer ID" placeholder="Customer ID" />
    <input id="__field_mat_99" data-sap-ui="materialFieldV2"
      aria-label="Material" placeholder="Material" />
    <input id="__field_qty_99" data-sap-ui="quantityFieldV2"
      aria-label="Quantity" type="number" value="1" />
    <button type="button" id="__btn_submit_99" data-sap-ui="submitSalesOrderAction"
      aria-label="Create Sales Order" onclick="submitOrderV2()">Create Sales Order</button>
  </form>
  <div id="__status_msg_99" role="status" data-sap-ui="salesOrderConfirmationBanner"
    aria-label="Order Status Banner">READY</div>
  <script>
    async function submitOrderV2() {
      const customer_id = document.querySelector("[data-sap-ui='customerFieldV2']").value;
      const material = document.querySelector("[data-sap-ui='materialFieldV2']").value;
      const qtySel = "[data-sap-ui='quantityFieldV2']";
      const quantity = parseInt(document.querySelector(qtySel).value || "0", 10);
      const order_ref = "SO-" + Math.random().toString(16).slice(2, 10).toUpperCase();
      const resp = await fetch("/api/orders", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({order_ref, customer_id, material, quantity, unit_price: 100.0})
      });
      const body = await resp.json();
      const banner = document.querySelector("[data-sap-ui='salesOrderConfirmationBanner']");
      const msg = resp.ok ? ("CREATED " + body.order_ref) : ("ERROR " + JSON.stringify(body));
      banner.textContent = msg;
    }
  </script>
</body>
</html>"""


class OrderRequest(BaseModel):
    order_ref: str
    customer_id: str
    material: str
    quantity: int = Field(..., gt=0)
    unit_price: float = 100.0


def create_testbed_app(sql_adapter: SQLAdapter, kafka_broker: LocalKafkaBroker) -> FastAPI:
    """Create a FastAPI testbed wired to SQLite and LocalKafkaBroker."""
    sql_adapter.execute(
        """
        CREATE TABLE IF NOT EXISTS sales_orders (
            order_ref TEXT PRIMARY KEY,
            customer_id TEXT NOT NULL,
            material TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            total_amount REAL NOT NULL,
            status TEXT NOT NULL
        )
        """
    )
    kafka_adapter = KafkaAdapter(mode="local", local_broker=kafka_broker)
    app = FastAPI(title="Nexus QA SAP/API/Kafka/SQL Testbed")

    @app.get("/fiori", response_class=HTMLResponse)
    def fiori_v1() -> str:
        return FIORI_HTML_V1

    @app.get("/fiori-drifted", response_class=HTMLResponse)
    def fiori_drifted() -> str:
        return FIORI_HTML_DRIFTED

    @app.get("/sap/opu/odata/sap/API_SALES_ORDER_SRV/")
    def odata_service_root(
        response: Response,
        x_csrf_token: str | None = Header(default=None),
    ) -> dict[str, Any]:
        if x_csrf_token == "Fetch":
            response.headers["x-csrf-token"] = "sap-csrf-token-valid"
        return {"d": {"EntitySets": ["A_SalesOrder"]}}

    @app.post("/api/orders", status_code=201)
    def create_order(payload: OrderRequest) -> dict[str, Any]:
        if not payload.customer_id.strip():
            raise HTTPException(status_code=422, detail="customer_id must not be empty")
        total = round(payload.quantity * payload.unit_price, 2)
        sql_adapter.execute(
            """
            INSERT OR REPLACE INTO sales_orders
            (order_ref, customer_id, material, quantity, unit_price, total_amount, status)
            VALUES (
                :order_ref, :customer_id, :material, :quantity,
                :unit_price, :total_amount, :status
            )
            """,
            {
                "order_ref": payload.order_ref,
                "customer_id": payload.customer_id,
                "material": payload.material,
                "quantity": payload.quantity,
                "unit_price": payload.unit_price,
                "total_amount": total,
                "status": "CREATED",
            },
        )
        event = TestDataFactory.kafka_order_event(
            {
                "order_ref": payload.order_ref,
                "customer_id": payload.customer_id,
                "material": payload.material,
                "quantity": payload.quantity,
                "total_amount": total,
            }
        )
        kafka_adapter.publish("sap.orders.created", event, key=payload.order_ref)
        return {
            "order_ref": payload.order_ref,
            "customer_id": payload.customer_id,
            "total_amount": total,
            "status": "CREATED",
        }

    return app

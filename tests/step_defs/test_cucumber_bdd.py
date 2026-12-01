"""Auto-generated Cucumber (pytest-bdd) step definitions."""

from __future__ import annotations

from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

FEATURES_DIR = Path(r"C:/Users/mukes/Playwright_AI/features")  # noqa: E501
for _feature_file in sorted(FEATURES_DIR.glob("*.feature")):
    scenarios(str(_feature_file))


@pytest.fixture()
def bdd_state() -> dict:
    return {}


@given("the heterogeneous testbed environment is ready")
def testbed_ready(testbed_context: dict, bdd_state: dict) -> None:
    bdd_state["ctx"] = testbed_context


@given(parsers.parse('a "{case_type}" sales order "{order_ref}" with quantity {quantity:d}'))
def prepare_order_data(
    case_type: str,
    order_ref: str,
    quantity: int,
    bdd_state: dict,
) -> None:
    bdd_state["case_type"] = case_type
    bdd_state["order_ref"] = order_ref
    bdd_state["quantity"] = quantity


@when(parsers.parse('I execute the "{domain}" verification flow for "{order_ref}"'))
def execute_domain_flow(domain: str, order_ref: str, bdd_state: dict) -> None:
    ctx = bdd_state["ctx"]
    case_type = bdd_state["case_type"]
    quantity = bdd_state["quantity"]

    if domain == "API":
        api = ctx["api"]
        if case_type == "negative":
            resp = api.request(
                "POST",
                "/orders",
                json_body={
                    "order_ref": order_ref,
                    "customer_id": "",
                    "material": "MAT-1",
                    "quantity": quantity,
                },
                expected_status=422,
            )
            bdd_state["result"] = resp.status_code
        else:
            resp = api.request(
                "POST",
                "/orders",
                json_body={
                    "order_ref": order_ref,
                    "customer_id": "CUST-1001",
                    "material": "MAT-ERP-500",
                    "quantity": max(1, quantity),
                    "unit_price": 100.0,
                },
                expected_status=201,
                required_keys=["order_ref", "status", "total_amount"],
            )
            bdd_state["result"] = resp.body["order_ref"]
    elif domain == "KAFKA":
        ctx["api"].request(
            "POST",
            "/orders",
            json_body={
                "order_ref": order_ref,
                "customer_id": "CUST-1001",
                "material": "MAT-ERP-500",
                "quantity": max(1, quantity),
                "unit_price": 50.0,
            },
            expected_status=201,
        )
        rec = ctx["kafka"].wait_for_event(
            "sap.orders.created",
            predicate_key="data.order_ref",
            predicate_value=order_ref,
            required_schema_keys=["event_id", "event_type", "data"],
        )
        bdd_state["result"] = rec.value["event_type"]
    elif domain == "SQL":
        ctx["api"].request(
            "POST",
            "/orders",
            json_body={
                "order_ref": order_ref,
                "customer_id": "CUST-1001",
                "material": "MAT-ERP-500",
                "quantity": 2,
                "unit_price": 75.0,
            },
            expected_status=201,
        )
        row = ctx["sql"].assert_row_exists(
            "sales_orders",
            "order_ref",
            order_ref,
            {"status": "CREATED"},
        )
        bdd_state["result"] = row["total_amount"]
    elif domain == "SAP":
        from tests.pages.sap_fiori_order_page import SAPSalesOrderPage

        pom = SAPSalesOrderPage(ctx["fiori"])
        pom.open(f"{ctx['base_url']}/fiori")
        if case_type == "negative":
            bdd_state["result"] = "NEGATIVE_SKIP"
        else:
            bdd_state["result"] = pom.create_order(
                "CUST-1001", "MAT-ERP-500", max(1, quantity)
            )
    elif domain == "GIT":
        bdd_state["result"] = ctx["git"].is_git_repo()


@then(parsers.parse('the "{domain}" verification succeeds for "{case_type}" case'))
def verify_domain_outcome(domain: str, case_type: str, bdd_state: dict) -> None:
    result = bdd_state.get("result")
    if domain == "API":
        expected = 422 if case_type == "negative" else bdd_state["order_ref"]
        assert result == expected
    elif domain == "KAFKA":
        assert result == "OrderCreated"
    elif domain == "SQL":
        assert result == 150.0
    elif domain == "SAP":
        if case_type != "negative":
            assert "CREATED" in str(result).upper()
    elif domain == "GIT":
        assert result is True
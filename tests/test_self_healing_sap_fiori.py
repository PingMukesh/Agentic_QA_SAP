"""Live Playwright self-healing test against drifted SAP Fiori UI + Git auto-branching."""

from __future__ import annotations

import shutil
from pathlib import Path

from playwright.sync_api import Page, expect

from nexus_qa.adapters.git_adapter import GitAdapter
from nexus_qa.adapters.kafka_adapter import KafkaAdapter
from nexus_qa.adapters.sap_adapter import SAPFioriAdapter


def test_sap_fiori_self_healing_and_git_patch(
    testbed_server: dict,
    temp_git_repo: Path,
    page: Page,
) -> None:
    """Break all SAP Fiori data-sap-ui selectors on /fiori-drifted and verify live healing."""
    pom_src = Path("tests/pages/sap_fiori_order_page.py")
    pom_file = temp_git_repo / "sap_fiori_order_page.py"
    shutil.copy2(pom_src, pom_file)

    git = GitAdapter(temp_git_repo)
    git.stage_and_commit([pom_file], "chore: add baseline SAP Fiori Page Object")

    fiori = SAPFioriAdapter(page=page, source_file=pom_file, default_timeout_ms=1000)
    page.goto(f"{testbed_server['base_url']}/fiori-drifted")
    fiori.wait_for_ui5_idle()

    # Old v1 selectors do NOT exist in /fiori-drifted -> SelfHealingEngine heals them live!
    fiori.fill("[data-sap-ui='customerInput']", "CUST-HEAL-9", intent_hint="Customer ID")
    fiori.fill("[data-sap-ui='materialInput']", "MAT-S4-777", intent_hint="Material")
    fiori.fill("[data-sap-ui='quantityInput']", "4", intent_hint="Quantity")
    fiori.click("[data-sap-ui='createOrderBtn']", intent_hint="Create Sales Order")

    resolved_banner = fiori._locate_with_healing(
        "[data-sap-ui='orderStatusBanner']", intent_hint="Order Status Banner"
    )
    expect(page.locator(resolved_banner).first).not_to_have_text("READY", timeout=5000)
    banner = fiori.text_content(resolved_banner, intent_hint="Order Status Banner")

    assert banner.startswith("CREATED SO-")
    order_ref = banner.replace("CREATED ", "").strip()

    # Verify the drifted UI submission propagated end-to-end to Kafka and SQL!
    kafka = KafkaAdapter(mode="local", local_broker=testbed_server["kafka_broker"])
    event = kafka.wait_for_event(
        "sap.orders.created",
        predicate_key="data.order_ref",
        predicate_value=order_ref,
        required_schema_keys=["event_id", "event_type", "data"],
    )
    assert event.value["data"]["customer_id"] == "CUST-HEAL-9"

    row = testbed_server["sql"].assert_row_exists(
        "sales_orders",
        "order_ref",
        order_ref,
        {"customer_id": "CUST-HEAL-9", "quantity": 4, "total_amount": 400.0},
    )
    assert row["status"] == "CREATED"

    # Verify Page Object was patched on disk and committed on an ai-heal branch
    assert len(fiori.healing_events) >= 4
    patched_text = pom_file.read_text(encoding="utf-8")
    assert "Create Sales Order" in patched_text or "submitSalesOrderAction" in patched_text

    branch = git.create_branch("ai-heal/heal-e2e-01")
    git.stage_and_commit([pom_file], "chore(qa-heal): auto-heal SAP Fiori selectors")
    assert branch == "ai-heal/heal-e2e-01"
    assert git.current_branch() == "ai-heal/heal-e2e-01"

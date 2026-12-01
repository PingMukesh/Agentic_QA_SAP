"""SAP Fiori Page Object wired with SelfHealingEngine."""

from __future__ import annotations

from pathlib import Path

from playwright.sync_api import expect

from nexus_qa.adapters.sap_adapter import SAPFioriAdapter


class SAPSalesOrderPage:
    """Page Object for SAP Fiori Manage Sales Orders app."""

    CUSTOMER_INPUT = "[data-sap-ui='customerInput']"
    MATERIAL_INPUT = "[data-sap-ui='materialInput']"
    QUANTITY_INPUT = "[data-sap-ui='quantityInput']"
    CREATE_BTN = "[data-sap-ui='createOrderBtn']"
    STATUS_BANNER = "[data-sap-ui='orderStatusBanner']"

    def __init__(self, adapter: SAPFioriAdapter) -> None:
        self.adapter = adapter
        self.adapter.source_file = Path(__file__)

    def open(self, base_url: str) -> None:
        self.adapter.page.goto(base_url)
        self.adapter.wait_for_ui5_idle()

    def create_order(self, customer_id: str, material: str, quantity: int) -> str:
        self.adapter.fill(self.CUSTOMER_INPUT, customer_id, intent_hint="customer id input")
        self.adapter.fill(self.MATERIAL_INPUT, material, intent_hint="material input")
        self.adapter.fill(self.QUANTITY_INPUT, str(quantity), intent_hint="quantity input")
        self.adapter.click(self.CREATE_BTN, intent_hint="create sales order submit button")
        resolved_banner = self.adapter._locate_with_healing(
            self.STATUS_BANNER, intent_hint="order status banner"
        )
        expect(self.adapter.page.locator(resolved_banner).first).not_to_have_text(
            "READY", timeout=5000
        )
        return self.adapter.text_content(resolved_banner, intent_hint="order status banner")

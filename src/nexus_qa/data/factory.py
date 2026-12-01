"""Test Data Factory for SAP Orders, REST APIs, Kafka events, and SQL seeding."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any


class TestDataFactory:
    """Generates isolated, traceable, and boundary-aware test datasets."""

    @staticmethod
    def sales_order_payload(
        *,
        customer_id: str = "CUST-1001",
        material: str = "MAT-ERP-500",
        quantity: int = 5,
        currency: str = "EUR",
        unit_price: float = 120.50,
        case_type: str = "positive",
    ) -> dict[str, Any]:
        """Build an SAP Sales Order payload tailored to positive, negative, or boundary cases."""
        run_tag = uuid.uuid4().hex[:8].upper()
        if case_type == "boundary":
            quantity = 1
            unit_price = 0.01
        elif case_type == "negative":
            quantity = -3
            customer_id = ""

        return {
            "order_ref": f"SO-{run_tag}",
            "customer_id": customer_id,
            "material": material,
            "quantity": quantity,
            "unit_price": unit_price,
            "total_amount": round(quantity * unit_price, 2),
            "currency": currency,
            "sales_org": "1000",
            "distribution_channel": "10",
            "created_at": datetime.now(UTC).isoformat(),
        }

    @staticmethod
    def kafka_order_event(
        order_payload: dict[str, Any], event_type: str = "OrderCreated"
    ) -> dict[str, Any]:
        """Wrap a sales order payload in a canonical Kafka CloudEvent-style envelope."""
        return {
            "event_id": str(uuid.uuid4()),
            "event_type": event_type,
            "source": "sap.s4hana.sales",
            "schema_version": "1.0",
            "timestamp": datetime.now(UTC).isoformat(),
            "data": order_payload,
        }

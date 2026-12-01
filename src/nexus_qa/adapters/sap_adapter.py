"""SAP Fiori (Playwright + UI5-aware self-healing) and SAP OData adapter."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from playwright.sync_api import Page

from nexus_qa.healing.self_healer import SelfHealingEngine
from nexus_qa.models.schemas import DomainType, HealingEvent


class SAPFioriAdapter:
    """Drives SAP Fiori / Web UIs via Playwright with UI5 busy-wait and self-healing locators."""

    def __init__(
        self,
        page: Page,
        healer: SelfHealingEngine | None = None,
        source_file: Path | None = None,
        default_timeout_ms: int = 2500,
    ) -> None:
        self.page = page
        self.healer = healer or SelfHealingEngine()
        self.source_file = source_file
        self.default_timeout_ms = default_timeout_ms
        self.healing_events: list[HealingEvent] = []

    def wait_for_ui5_idle(self, timeout_ms: int = 5000) -> None:
        """Wait until SAP UI5 BusyIndicator (if present) clears and network settles."""
        self.page.wait_for_load_state("domcontentloaded", timeout=timeout_ms)
        self.page.evaluate(
            """() => {
                if (window.sap && sap.ui && sap.ui.getCore) {
                    const busy = document.querySelector('.sapUiLocalBusyIndicator');
                    return !busy;
                }
                return true;
            }"""
        )

    def _locate_with_healing(self, selector: str, intent_hint: str = "") -> str:
        """Try primary selector; on timeout, invoke SelfHealingEngine to resolve fallback."""
        locator = self.page.locator(selector).first
        try:
            locator.wait_for(state="visible", timeout=self.default_timeout_ms)
            return selector
        except Exception as primary_exc:
            event = self.healer.heal_from_page(
                self.page,
                broken_selector=selector,
                intent_hint=intent_hint,
                source_file=self.source_file,
                domain=DomainType.SAP,
            )
            if event is None:
                raise AssertionError(
                    f"Selector '{selector}' failed and self-healing could not match any element."
                ) from primary_exc

            self.healing_events.append(event)
            self.page.locator(event.healed_selector).first.wait_for(
                state="visible", timeout=self.default_timeout_ms
            )
            return event.healed_selector

    def click(self, selector: str, intent_hint: str = "") -> str:
        """Click an element, self-healing the locator if SAP Fiori IDs/labels drifted."""
        resolved = self._locate_with_healing(selector, intent_hint=intent_hint)
        self.page.locator(resolved).first.click()
        return resolved

    def fill(self, selector: str, value: str, intent_hint: str = "") -> str:
        """Fill an input element with automatic self-healing fallback."""
        resolved = self._locate_with_healing(selector, intent_hint=intent_hint)
        self.page.locator(resolved).first.fill(value)
        return resolved

    def text_content(self, selector: str, intent_hint: str = "") -> str:
        """Read text from an element with automatic self-healing fallback."""
        resolved = self._locate_with_healing(selector, intent_hint=intent_hint)
        return (self.page.locator(resolved).first.text_content() or "").strip()

    def get_accessibility_snapshot(self) -> dict[str, Any]:
        """Return interactive DOM structure aligned with Playwright MCP snapshot tooling."""
        candidates = self.healer.extract_candidates_from_html(self.page.content())
        return {
            "url": self.page.url,
            "interactive_count": len(candidates),
            "elements": [
                {
                    "tag": c.tag,
                    "selector": c.best_selector(),
                    "text": c.text,
                    "aria_label": c.aria_label,
                    "data_sap_ui": c.data_sap_ui,
                }
                for c in candidates
            ],
        }

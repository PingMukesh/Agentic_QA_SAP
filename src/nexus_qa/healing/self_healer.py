"""Self-healing locator engine using DOM / SAP UI5 / accessibility similarity."""

from __future__ import annotations

import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

from bs4 import BeautifulSoup

from nexus_qa.models.schemas import DomainType, HealingEvent


@dataclass
class CandidateElement:
    """DOM element candidate extracted from a live page or HTML snapshot."""

    tag: str
    elem_id: str = ""
    text: str = ""
    aria_label: str = ""
    name: str = ""
    placeholder: str = ""
    data_testid: str = ""
    data_sap_ui: str = ""
    role: str = ""
    classes: str = ""

    def best_selector(self) -> str:
        """Choose the most resilient Playwright selector for this element."""
        if self.data_testid:
            return f"[data-testid='{self.data_testid}']"
        if self.data_sap_ui:
            return f"[data-sap-ui='{self.data_sap_ui}']"
        if self.aria_label:
            return f"{self.tag}[aria-label='{self.aria_label}']"
        if self.name:
            return f"{self.tag}[name='{self.name}']"
        if self.elem_id:
            return f"#{self.elem_id}"
        if self.text:
            clean = self.text.strip().replace("'", "\\'")
            return f"{self.tag}:has-text('{clean}')"
        return self.tag


@dataclass
class HealingCandidate:
    selector: str
    confidence: float
    strategy: str


def _tokenize(value: str) -> list[str]:
    # Split camelCase/PascalCase first (e.g. quantityInput -> quantity Input)
    spaced = re.sub(r"([a-z])([A-Z])", r"\1 \2", value)
    return [t for t in re.split(r"[^a-zA-Z0-9]+", spaced.lower()) if t]


def _clean_selector_text(selector: str) -> str:
    # Strip CSS wrapper tokens like data-sap-ui / data-testid / brackets
    cleaned = re.sub(r"\[(?:data-sap-ui|data-testid|aria-label|name)=", " ", selector)
    return " ".join(_tokenize(cleaned))


def _similarity(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    seq_ratio = SequenceMatcher(None, a.lower(), b.lower()).ratio()
    toks_a, toks_b = set(_tokenize(a)), set(_tokenize(b))
    jaccard = len(toks_a & toks_b) / max(1, len(toks_a | toks_b))
    containment = len(toks_a & toks_b) / max(1, min(len(toks_a), len(toks_b)))
    return max(seq_ratio, jaccard, containment * 0.9)


class SelfHealingEngine:
    """Finds resilient fallback locators when UI/SAP Fiori selectors drift, and patches code."""

    INTERACTIVE_TAGS = ("button", "input", "select", "textarea", "a", "span", "div")

    def extract_candidates_from_html(self, html: str) -> list[CandidateElement]:
        """Parse an HTML snapshot into interactive CandidateElement descriptors."""
        soup = BeautifulSoup(html, "html.parser")
        candidates: list[CandidateElement] = []
        for el in soup.find_all(self.INTERACTIVE_TAGS):
            if el.name in {"span", "div"} and not (
                el.get("role")
                or el.get("data-sap-ui")
                or el.get("data-testid")
                or el.get("aria-label")
            ):
                continue
            candidates.append(
                CandidateElement(
                    tag=el.name,
                    elem_id=str(el.get("id", "")),
                    text=el.get_text(" ", strip=True),
                    aria_label=str(el.get("aria-label", "")),
                    name=str(el.get("name", "")),
                    placeholder=str(el.get("placeholder", "")),
                    data_testid=str(el.get("data-testid", "")),
                    data_sap_ui=str(el.get("data-sap-ui", "")),
                    role=str(el.get("role", "")),
                    classes=" ".join(el.get("class", []) or []),
                )
            )
        return candidates

    def find_best_match(
        self,
        broken_selector: str,
        html: str,
        intent_hint: str = "",
        min_confidence: float = 0.45,
    ) -> HealingCandidate | None:
        """Score every interactive DOM element against broken selector + semantic intent."""
        candidates = self.extract_candidates_from_html(html)
        if not candidates:
            return None

        cleaned_sel = _clean_selector_text(broken_selector)
        queries = [q for q in (intent_hint.strip(), cleaned_sel) if q]
        best: HealingCandidate | None = None

        for cand in candidates:
            signals = {
                "data-sap-ui": max(_similarity(q, cand.data_sap_ui) for q in queries) * 1.15,
                "data-testid": max(_similarity(q, cand.data_testid) for q in queries) * 1.15,
                "aria-label": max(_similarity(q, cand.aria_label) for q in queries) * 1.10,
                "text": max(_similarity(q, cand.text) for q in queries) * 1.05,
                "name": max(_similarity(q, cand.name) for q in queries) * 1.00,
                "placeholder": max(_similarity(q, cand.placeholder) for q in queries) * 0.95,
                "id": max(_similarity(q, cand.elem_id) for q in queries) * 0.90,
            }
            top_strategy, top_score = max(signals.items(), key=lambda kv: kv[1])
            # Small bonus if tag appears explicitly in the broken selector
            if broken_selector.lower().startswith(cand.tag):
                top_score += 0.05
            confidence = min(0.99, round(top_score, 3))
            if confidence >= min_confidence and (best is None or confidence > best.confidence):
                best = HealingCandidate(
                    selector=cand.best_selector(),
                    confidence=confidence,
                    strategy=f"dom_similarity:{top_strategy}",
                )
        return best

    def patch_source_file(self, file_path: Path, old_selector: str, new_selector: str) -> bool:
        """Replace broken selector literal in a Page Object or test file on disk."""
        if not file_path.exists():
            return False
        content = file_path.read_text(encoding="utf-8")
        if old_selector not in content:
            return False
        updated = content.replace(old_selector, new_selector, 1)
        file_path.write_text(updated, encoding="utf-8")
        return True

    def heal_from_page(
        self,
        page: Any,
        broken_selector: str,
        intent_hint: str = "",
        source_file: Path | None = None,
        domain: DomainType = DomainType.SAP,
    ) -> HealingEvent | None:
        """Inspect live Playwright page DOM, find fallback selector, and optionally patch disk."""
        html = page.content()
        match = self.find_best_match(broken_selector, html, intent_hint=intent_hint)
        if match is None:
            return None

        patched = False
        if source_file is not None:
            patched = self.patch_source_file(source_file, broken_selector, match.selector)

        return HealingEvent(
            domain=domain,
            file_path=str(source_file) if source_file else "<runtime>",
            original_selector=broken_selector,
            healed_selector=match.selector,
            strategy=match.strategy,
            confidence=match.confidence,
            patched_on_disk=patched,
        )

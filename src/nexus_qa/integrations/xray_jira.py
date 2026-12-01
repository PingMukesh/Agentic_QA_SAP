"""Jira & Xray exporter for test cases, execution results, and defect payloads."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from nexus_qa.models.schemas import DefectReport, ExecutionResult, TestCaseSpec


class XrayJiraExporter:
    """Formats and exports test specifications and defects for Jira / Xray Cloud."""

    def __init__(self, project_key: str = "QA") -> None:
        self.project_key = project_key

    def to_xray_test_cases(self, test_cases: list[TestCaseSpec]) -> list[dict[str, Any]]:
        """Convert TestCaseSpec list into Xray Bulk Test Import JSON."""
        return [
            {
                "testtype": "Manual" if tc.domain.value == "SAP" else "Automated",
                "fields": {
                    "project": {"key": self.project_key},
                    "summary": f"[{tc.tc_id}] {tc.title}",
                    "labels": [tc.domain.value, tc.priority.value, *tc.xray_labels],
                    "description": f"Requirement: {tc.req_id} | AC: {tc.ac_id}",
                },
                "xray_test_repository_folder": f"/{tc.domain.value}/{tc.req_id}",
                "steps": [
                    {
                        "action": f"[{s.domain.value}] {s.action}",
                        "data": json.dumps(s.payload) if s.payload else s.target,
                        "result": s.expected,
                    }
                    for s in tc.steps
                ],
            }
            for tc in test_cases
        ]

    def to_xray_execution_report(self, results: list[ExecutionResult]) -> dict[str, Any]:
        """Generate Xray JSON execution report ready for /api/v2/import/execution."""
        status_map = {
            "passed": "PASSED",
            "healed_and_passed": "PASSED",
            "failed": "FAILED",
            "skipped": "TODO",
        }
        return {
            "info": {
                "summary": "Nexus QA Multi-Agent Automated Execution",
                "project": self.project_key,
            },
            "tests": [
                {
                    "testKey": res.tc_id,
                    "status": status_map.get(res.status, "FAILED"),
                    "comment": (
                        f"Self-healed {len(res.healing_events)} selector(s)"
                        if res.healing_events
                        else res.error_message or "Executed cleanly"
                    ),
                }
                for res in results
            ],
        }

    def write_exports(
        self,
        output_dir: Path,
        test_cases: list[TestCaseSpec],
        results: list[ExecutionResult],
        defects: list[DefectReport],
    ) -> dict[str, Path]:
        output_dir.mkdir(parents=True, exist_ok=True)
        tc_path = output_dir / "xray_test_cases.json"
        exec_path = output_dir / "xray_execution_results.json"
        defects_path = output_dir / "jira_defects.json"

        tc_path.write_text(
            json.dumps(self.to_xray_test_cases(test_cases), indent=2), encoding="utf-8"
        )
        exec_path.write_text(
            json.dumps(self.to_xray_execution_report(results), indent=2), encoding="utf-8"
        )
        defects_path.write_text(
            json.dumps([d.model_dump() for d in defects], indent=2), encoding="utf-8"
        )
        return {"test_cases": tc_path, "execution": exec_path, "defects": defects_path}

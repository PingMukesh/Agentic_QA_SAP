"""Strongly typed schemas connecting requirements, test cases, codegen, and healing."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class DomainType(StrEnum):
    API = "API"
    KAFKA = "KAFKA"
    SAP = "SAP"
    SQL = "SQL"
    GIT = "GIT"
    E2E = "E2E"


class RiskLevel(StrEnum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class Priority(StrEnum):
    P0 = "P0"
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"


class AcceptanceCriterion(BaseModel):
    ac_id: str
    description: str
    domains: list[DomainType] = Field(default_factory=list)
    boundary_values: list[str] = Field(default_factory=list)


class Requirement(BaseModel):
    req_id: str
    title: str
    description: str
    jira_epic: str = "SAP-EPIC-1"
    risk: RiskLevel = RiskLevel.HIGH
    domains: list[DomainType] = Field(default_factory=list)
    acceptance_criteria: list[AcceptanceCriterion] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class TestStep(BaseModel):
    step_no: int
    domain: DomainType
    action: str
    target: str = ""
    payload: dict[str, Any] = Field(default_factory=dict)
    expected: str


class TestCaseSpec(BaseModel):
    tc_id: str
    req_id: str
    ac_id: str
    title: str
    domain: DomainType
    priority: Priority = Priority.P1
    case_type: str = "positive"  # positive | negative | boundary | e2e
    preconditions: list[str] = Field(default_factory=list)
    test_data: dict[str, Any] = Field(default_factory=dict)
    steps: list[TestStep] = Field(default_factory=list)
    xray_labels: list[str] = Field(default_factory=list)


class GeneratedArtifact(BaseModel):
    file_path: str
    artifact_type: str  # page_object | client | test_suite | fixture
    domain: DomainType
    test_case_ids: list[str] = Field(default_factory=list)
    lint_passed: bool = True


class HealingEvent(BaseModel):
    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    domain: DomainType
    file_path: str
    original_selector: str
    healed_selector: str
    strategy: str
    confidence: float
    patched_on_disk: bool = False
    git_branch: str = ""


class ExecutionResult(BaseModel):
    tc_id: str
    domain: DomainType
    status: str  # passed | failed | healed_and_passed | skipped
    duration_ms: float = 0.0
    error_message: str = ""
    healing_events: list[HealingEvent] = Field(default_factory=list)


class DefectReport(BaseModel):
    defect_id: str
    tc_id: str
    req_id: str
    summary: str
    severity: RiskLevel
    classification: str  # product_defect | locator_drift | schema_drift | environment_issue
    steps_to_reproduce: list[str] = Field(default_factory=list)
    expected_result: str
    actual_result: str
    jira_payload: dict[str, Any] = Field(default_factory=dict)


class CoverageReport(BaseModel):
    total_requirements: int
    covered_requirements: int
    total_acceptance_criteria: int
    covered_acceptance_criteria: int
    ac_coverage_pct: float
    risk_weighted_coverage_pct: float
    domain_distribution: dict[str, int] = Field(default_factory=dict)
    uncovered_ac_ids: list[str] = Field(default_factory=list)
    traceability_matrix: dict[str, list[str]] = Field(default_factory=dict)
    execution_pass_rate_pct: float = 0.0
    recommendations: list[str] = Field(default_factory=list)


class PipelineContext(BaseModel):
    run_id: str
    requirements: list[Requirement] = Field(default_factory=list)
    test_cases: list[TestCaseSpec] = Field(default_factory=list)
    generated_artifacts: list[GeneratedArtifact] = Field(default_factory=list)
    execution_results: list[ExecutionResult] = Field(default_factory=list)
    healing_events: list[HealingEvent] = Field(default_factory=list)
    defects: list[DefectReport] = Field(default_factory=list)
    coverage_report: CoverageReport | None = None
    finops_usage: dict[str, Any] = Field(default_factory=dict)

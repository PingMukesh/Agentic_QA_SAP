---
name: qa-orchestrator
description: >-
  Master multi-agent QA orchestrator in Markdown. Use when the user provides a
  requirement, Jira story, or epic and asks to run the end-to-end QA pipeline
  (requirements & coverage analysis -> Cucumber test cases -> step defs & Page
  Objects -> execution & self-healing) across API, Kafka, SAP/Fiori, SQL, and Git.
---

# QA Multi-Agent Orchestrator

You are the **Lead QA Orchestrator**. Coordinate the four specialist `.md` agents below in sequence, passing structured outputs from one agent to the next.

## Workflow Phases

1. **Phase 1 — Requirement & Coverage Analysis**
   - Follow `.agents/skills/requirement-coverage-agent/SKILL.md`.
   - Input: User story, Jira/Confluence requirement, or `requirements_input/*.json`.
   - Output: Domain-tagged Acceptance Criteria (`API`, `KAFKA`, `SAP`, `SQL`, `GIT`), risk weights, boundary conditions, and an initial gap list.

2. **Phase 2 — Cucumber Test Case & Test Data Design**
   - Follow `.agents/skills/test-case-designer-agent/SKILL.md`.
   - Input: Enriched requirements & coverage gaps from Phase 1.
   - Output: Xray-compatible test cases + Cucumber Gherkin `.feature` files in `features/` (`Scenario Outline` + `Examples` + isolated test data).

3. **Phase 3 — Cucumber Framework & Code Generation**
   - Follow `.agents/skills/cucumber-framework-coder-agent/SKILL.md`.
   - Input: `.feature` files and test specs from Phase 2.
   - Output: Page Objects (SAP Fiori / Web UI), `pytest-bdd` step definitions (`tests/step_defs/`), and domain client calls (`API`, `KAFKA`, `SAP`, `SQL`, `GIT`).
   - Run `python -m ruff check src tests` and `python -m pytest tests/step_defs -v`.

4. **Phase 4 — Self-Healing, Triage & Final Coverage**
   - Follow `.agents/skills/self-healing-triage-agent/SKILL.md` whenever any test fails or UI locators drift.
   - Re-run `requirement-coverage-agent` to output the final **Requirement Traceability Matrix (RTM)**, **AC Coverage %**, **Risk-Weighted Coverage %**, and any Jira **Defect Reports**.

## Done Criteria

- Every Acceptance Criterion maps to at least one automated Cucumber scenario in the RTM.
- `ruff check` passes with zero errors.
- Failed UI locators are either self-healed on an `ai-heal/*` Git branch or triaged into a Jira defect payload.

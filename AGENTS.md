# Nexus QA — Markdown Multi-Agent & MCP Test Automation Rules

This workspace uses **Markdown-based AI Agents** (`.agents/skills/*/SKILL.md` and `.github/agents/*.agent.md`) to orchestrate **Cucumber BDD** test automation across **API**, **Kafka**, **SAP & Fiori**, **SQL**, and **Git**, powered by **MCP Servers** (`mcp/mcp_config.json`).

## Configured MCP Servers (`mcp/mcp_config.json`)

- **`playwright`** (`npx @playwright/mcp@latest`): Live browser navigation, DOM/accessibility snapshots, and SAP Fiori UI inspection.
- **`kafka`** (`python -m nexus_qa.mcp_servers.kafka_mcp`): `kafka_publish_event`, `kafka_consume_events`, `kafka_assert_event` for streaming coverage.
- **`sql`** (`python -m nexus_qa.mcp_servers.sql_mcp`): `sql_query`, `sql_inspect_schema`, `sql_assert_row` for database & schema coverage.
- **`sap`** (`python -m nexus_qa.mcp_servers.sap_mcp`): `sap_odata_fetch_csrf`, `sap_odata_request`, `sap_fiori_heal_selector` for SAP Gateway OData & UI5 healing.

## Multi-Agent Pipeline (Execution Order)

1. **Requirement & Coverage Agent** (`.agents/skills/requirement-coverage-agent/SKILL.md`)
   - Parse Jira/Confluence/JSON requirements and acceptance criteria (ACs).
   - Tag domains (`API`, `KAFKA`, `SAP`, `SQL`, `GIT`) and boundary conditions.
   - Use `sql_inspect_schema` / `kafka_consume_events` / `sap_odata_fetch_csrf` MCP tools when live schema/contract discovery is needed.
   - Produce a **Requirement Traceability Matrix (RTM)**, **AC Coverage %**, **Risk-Weighted Coverage %**, and gap list.
2. **Test Case Designer Agent** (`.agents/skills/test-case-designer-agent/SKILL.md`)
   - Design positive, negative, boundary, and cross-system E2E scenarios.
   - Author Cucumber **Gherkin `.feature`** files under `features/` (`Scenario Outline` + `Examples` + `@API` / `@KAFKA` / `@SAP` / `@SQL` / `@GIT` tags).
3. **Cucumber Framework Coder Agent** (`.agents/skills/cucumber-framework-coder-agent/SKILL.md`)
   - Implement Page Objects (`tests/pages/`) and `pytest-bdd` Step Definitions (`tests/step_defs/`) wired to `APIAdapter`, `KafkaAdapter`, `SAPFioriAdapter`, `SQLAdapter`, and `GitAdapter`.
   - Verify code with `python -m ruff check src tests testbed` and `python -m pytest`.
4. **Self-Healing & Defect Triage Agent** (`.agents/skills/self-healing-triage-agent/SKILL.md`)
   - Inspect live UI/SAP Fiori failures using **Playwright MCP** and **`sap_fiori_heal_selector`**, verify backend events/rows via **Kafka MCP** and **SQL MCP**, patch `tests/pages/`, and isolate fixes on `ai-heal/<run-id>` Git branches.
   - Classify root cause (`locator_drift` vs `schema_drift` vs `product_defect`) and generate Jira defect payloads.

## Core Engineering Guardrails
- Never hardcode secrets, SAP passwords, API keys, or production SQL credentials; read from `.env`.
- Keep `.feature` files business-readable (`Given`/`When`/`Then`) and isolate locators inside `tests/pages/`.
- Always run `python -m ruff check src tests testbed` and `python -m pytest` after changes.

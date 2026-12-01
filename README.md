# Nexus QA — Markdown Multi-Agent, Cucumber BDD & Multi-MCP Framework

A clean, **Markdown (`.md`) Multi-Agent** + **Cucumber BDD (`pytest-bdd`)** + **Multi-MCP** test automation suite for **API**, **Kafka**, **SAP & Fiori**, **SQL**, and **Git**.

## 1. Markdown Agents (`.md`)

- **Orchestrator Rules**: [AGENTS.md](AGENTS.md)
- **Antigravity Agent Skills**:
  - [qa-orchestrator](.agents/skills/qa-orchestrator/SKILL.md)
  - [requirement-coverage-agent](.agents/skills/requirement-coverage-agent/SKILL.md)
  - [test-case-designer-agent](.agents/skills/test-case-designer-agent/SKILL.md)
  - [cucumber-framework-coder-agent](.agents/skills/cucumber-framework-coder-agent/SKILL.md)
  - [self-healing-triage-agent](.agents/skills/self-healing-triage-agent/SKILL.md)
- **VS Code / GitHub Copilot Agents**: `.github/agents/*.agent.md`

## 2. MCP Servers (`mcp/mcp_config.json`)

| MCP Server | Command / Module | Purpose |
|---|---|---|
| `playwright` | `npx @playwright/mcp@latest` | Live browser DOM & accessibility inspection |
| `kafka` | `python -m nexus_qa.mcp_servers.kafka_mcp` | Publish, consume, and assert Kafka events |
| `sql` | `python -m nexus_qa.mcp_servers.sql_mcp` | Parameterized SQL queries, schema & row checks |
| `sap` | `python -m nexus_qa.mcp_servers.sap_mcp` | SAP OData CSRF/requests & Fiori UI5 healing |

## 3. Cucumber BDD & Verification

```bash
# Run Cucumber Gherkin scenarios (features/*.feature + tests/step_defs/)
python -m pytest tests/step_defs -v

# Run entire suite (Cucumber BDD + MCP Servers + Live SAP Fiori Self-Healing)
python -m pytest

# Lint code
python -m ruff check src tests testbed
```

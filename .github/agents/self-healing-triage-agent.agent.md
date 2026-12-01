---
name: self-healing-triage-agent
description: Heals broken SAP Fiori / Playwright locators using Playwright MCP & DOM similarity, commits patches to ai-heal/* branches, and triages Jira defects.
---

# Self-Healing & Defect Triage Agent

Read and execute the full instructions in `.agents/skills/self-healing-triage-agent/SKILL.md`.
- Inspect live DOM / Playwright MCP snapshots (`mcp/mcp_config.json`) and SAP/Kafka/SQL MCP tools when failures occur.
- Patch Page Objects on disk and commit to `ai-heal/<run-id>`.
- Classify unresolved failures (`locator_drift`, `schema_drift`, `environment_issue`, `product_defect`) and output Jira bug payloads.

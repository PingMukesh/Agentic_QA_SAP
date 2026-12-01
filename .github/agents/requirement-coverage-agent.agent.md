---
name: requirement-coverage-agent
description: Analyzes Jira/JSON requirements, tags API/Kafka/SAP/SQL/Git domains, computes RTM, AC coverage %, and risk-weighted coverage gaps.
---

# Requirement & Coverage Agent

Read and execute the full instructions in `.agents/skills/requirement-coverage-agent/SKILL.md`.
- Parse requirements into atomic `AC-*` items.
- Classify domains (`SAP`, `API`, `KAFKA`, `SQL`, `GIT`) and risk (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`).
- Inspect `features/*.feature` and `tests/` to compute the Requirement Traceability Matrix (RTM), AC Coverage %, Risk-Weighted Coverage %, and uncovered gaps.

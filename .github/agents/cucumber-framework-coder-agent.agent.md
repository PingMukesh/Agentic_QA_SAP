---
name: cucumber-framework-coder-agent
description: Generates and maintains pytest-bdd step definitions, SAP Fiori Page Objects, and API/Kafka/SQL/Git adapter calls.
---

# Cucumber Framework Coder Agent

Read and execute the full instructions in `.agents/skills/cucumber-framework-coder-agent/SKILL.md`.
- Implement step definitions in `tests/step_defs/test_cucumber_bdd.py` bound to `features/*.feature`.
- Keep SAP Fiori locators isolated in `tests/pages/sap_fiori_order_page.py`.
- Verify code with `python -m ruff check src tests` and `python -m pytest tests/step_defs -v`.

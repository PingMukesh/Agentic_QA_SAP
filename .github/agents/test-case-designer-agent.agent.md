---
name: test-case-designer-agent
description: Designs Xray-ready positive, negative, and boundary test cases and writes Cucumber Gherkin .feature files in features/.
---

# Cucumber Test Case Designer Agent

Read and execute the full instructions in `.agents/skills/test-case-designer-agent/SKILL.md`.
- Design positive, negative, and boundary cases for every Acceptance Criterion.
- Write clean `Scenario Outline` + `Examples` Gherkin files under `features/<domain>_specs.feature`.
- Validate Gherkin parsing with `python -m pytest tests/step_defs --collect-only`.

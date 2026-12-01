"""Environment-driven settings for heterogeneous test environments and MCP servers."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass
class FrameworkSettings:
    """Centralized configuration for domain adapters, Cucumber BDD, and MCP servers."""

    workspace_root: Path = field(default_factory=lambda: Path.cwd())
    features_dir: Path = field(default_factory=lambda: Path.cwd() / "features")
    step_defs_dir: Path = field(default_factory=lambda: Path.cwd() / "tests" / "step_defs")
    mcp_config_path: Path = field(
        default_factory=lambda: Path.cwd() / "mcp" / "mcp_config.json"
    )

    # Playwright
    playwright_headless: bool = field(
        default_factory=lambda: os.getenv("PLAYWRIGHT_HEADLESS", "true").lower() == "true"
    )

    # Heterogeneous System Endpoints
    api_base_url: str = field(
        default_factory=lambda: os.getenv("API_BASE_URL", "http://127.0.0.1:8765/api")
    )
    sap_fiori_base_url: str = field(
        default_factory=lambda: os.getenv("SAP_FIORI_BASE_URL", "http://127.0.0.1:8765/fiori")
    )
    sap_odata_base_url: str = field(
        default_factory=lambda: os.getenv(
            "SAP_ODATA_BASE_URL",
            "http://127.0.0.1:8765/sap/opu/odata/sap/API_SALES_ORDER_SRV",
        )
    )
    kafka_mode: str = field(default_factory=lambda: os.getenv("KAFKA_MODE", "local"))
    kafka_bootstrap_servers: str = field(
        default_factory=lambda: os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    )
    kafka_topic_prefix: str = field(
        default_factory=lambda: os.getenv("KAFKA_TOPIC_PREFIX", "sap.orders")
    )
    sql_database_url: str = field(
        default_factory=lambda: os.getenv("SQL_DATABASE_URL", "sqlite:///./testbed_mcp.db")
    )

    # Git / Jira / Xray
    git_auto_branch_heal: bool = field(
        default_factory=lambda: os.getenv("GIT_AUTO_BRANCH_HEAL", "true").lower() == "true"
    )
    jira_base_url: str = field(
        default_factory=lambda: os.getenv("JIRA_BASE_URL", "https://your-org.atlassian.net")
    )
    jira_project_key: str = field(default_factory=lambda: os.getenv("JIRA_PROJECT_KEY", "QA"))


def get_settings() -> FrameworkSettings:
    """Return a FrameworkSettings instance."""
    return FrameworkSettings()

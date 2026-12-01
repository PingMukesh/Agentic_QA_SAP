"""Pytest fixtures spinning up the local SAP/API/Kafka/SQL testbed and Playwright browser."""

from __future__ import annotations

import socket
import subprocess
import threading
import time
from collections.abc import Generator
from pathlib import Path

import pytest
import uvicorn
from playwright.sync_api import Browser, Page, sync_playwright

from nexus_qa.adapters.api_adapter import APIAdapter
from nexus_qa.adapters.git_adapter import GitAdapter
from nexus_qa.adapters.kafka_adapter import KafkaAdapter, LocalKafkaBroker
from nexus_qa.adapters.sap_adapter import SAPFioriAdapter
from nexus_qa.adapters.sql_adapter import SQLAdapter
from testbed.local_app import create_testbed_app


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


@pytest.fixture(scope="session")
def testbed_server(tmp_path_factory: pytest.TempPathFactory) -> Generator[dict, None, None]:
    db_dir = tmp_path_factory.mktemp("testbed_db")
    db_path = db_dir / "testbed.db"
    sql_adapter = SQLAdapter(f"sqlite:///{db_path.as_posix()}")
    kafka_broker = LocalKafkaBroker()
    app = create_testbed_app(sql_adapter, kafka_broker)

    port = _free_port()
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    # Wait for server socket readiness
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                break
        time.sleep(0.05)

    yield {
        "base_url": f"http://127.0.0.1:{port}",
        "sql": sql_adapter,
        "kafka_broker": kafka_broker,
    }

    server.should_exit = True
    thread.join(timeout=3.0)
    sql_adapter.dispose()


@pytest.fixture(scope="session")
def browser() -> Generator[Browser, None, None]:
    with sync_playwright() as pw:
        b = pw.chromium.launch(headless=True)
        yield b
        b.close()


@pytest.fixture()
def page(browser: Browser) -> Generator[Page, None, None]:
    context = browser.new_context()
    pg = context.new_page()
    yield pg
    context.close()


@pytest.fixture()
def temp_git_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "qa_repo"
    repo.mkdir()
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "qa-agent@example.com"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "Nexus QA Agent"], cwd=repo, check=True)
    readme = repo / "README.md"
    readme.write_text("# QA Repo\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, capture_output=True)
    return repo


@pytest.fixture()
def testbed_context(
    testbed_server: dict,
    temp_git_repo: Path,
    page: Page,
) -> Generator[dict, None, None]:
    base_url = testbed_server["base_url"]
    api = APIAdapter(f"{base_url}/api")
    kafka = KafkaAdapter(mode="local", local_broker=testbed_server["kafka_broker"])
    sql = testbed_server["sql"]
    git = GitAdapter(temp_git_repo)
    fiori = SAPFioriAdapter(page=page, default_timeout_ms=1500)

    yield {
        "base_url": base_url,
        "api": api,
        "kafka": kafka,
        "sql": sql,
        "git": git,
        "fiori": fiori,
        "page": page,
    }
    api.close()

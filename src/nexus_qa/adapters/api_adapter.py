"""RESTful API and SAP OData v2/v4 test adapter built on httpx."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import httpx


@dataclass
class APIResponseCheck:
    status_code: int
    latency_ms: float
    body: Any
    headers: dict[str, str]


class APIAdapter:
    """Executes REST and SAP OData requests with SLA and contract assertions."""

    def __init__(
        self,
        base_url: str,
        default_headers: dict[str, str] | None = None,
        timeout: float = 15.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.client = httpx.Client(
            base_url=self.base_url,
            headers=default_headers or {"Content-Type": "application/json"},
            timeout=timeout,
        )

    def request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
        expected_status: int | None = None,
        max_latency_ms: float | None = None,
        required_keys: list[str] | None = None,
    ) -> APIResponseCheck:
        """Send an HTTP request and optionally assert status, SLA latency, and JSON contract."""
        start = time.perf_counter()
        resp = self.client.request(
            method.upper(), path, json=json_body, params=params, headers=headers
        )
        latency_ms = round((time.perf_counter() - start) * 1000, 2)

        try:
            body: Any = resp.json()
        except ValueError:
            body = resp.text

        if expected_status is not None and resp.status_code != expected_status:
            raise AssertionError(
                f"API {method.upper()} {path} expected HTTP {expected_status}, "
                f"got {resp.status_code}: {body}"
            )
        if max_latency_ms is not None and latency_ms > max_latency_ms:
            raise AssertionError(
                f"API SLA breach on {path}: {latency_ms}ms > {max_latency_ms}ms"
            )
        if required_keys and isinstance(body, dict):
            missing = [k for k in required_keys if k not in body]
            if missing:
                raise AssertionError(f"API response schema drift; missing keys: {missing}")

        return APIResponseCheck(
            status_code=resp.status_code,
            latency_ms=latency_ms,
            body=body,
            headers=dict(resp.headers),
        )

    def fetch_odata_csrf_token(self, service_path: str = "/") -> str:
        """Fetch x-csrf-token required by SAP Gateway OData write operations."""
        resp = self.client.get(service_path, headers={"x-csrf-token": "Fetch"})
        return resp.headers.get("x-csrf-token", "")

    def close(self) -> None:
        self.client.close()

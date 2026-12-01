"""SQL database adapter built on SQLAlchemy for Postgres, SQLite, and Azure SQL."""

from __future__ import annotations

from typing import Any

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine


class SQLAdapter:
    """Provides parameterized query execution, seeding, schema checks, and row assertions."""

    def __init__(self, database_url: str) -> None:
        self.database_url = database_url
        self.engine: Engine = create_engine(database_url, future=True)

    def execute(self, sql: str, params: dict[str, Any] | None = None) -> None:
        """Execute a DDL/DML statement inside a committed transaction."""
        with self.engine.begin() as conn:
            conn.execute(text(sql), params or {})

    def fetch_all(self, sql: str, params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """Run a SELECT query and return rows as dictionaries."""
        with self.engine.connect() as conn:
            result = conn.execute(text(sql), params or {})
            return [dict(row._mapping) for row in result]

    def fetch_one(self, sql: str, params: dict[str, Any] | None = None) -> dict[str, Any] | None:
        rows = self.fetch_all(sql, params)
        return rows[0] if rows else None

    def assert_row_exists(
        self,
        table: str,
        where_col: str,
        where_val: Any,
        expected_fields: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Verify that a persisted SQL row exists and matches expected column values."""
        self._assert_valid_identifier(table)
        self._assert_valid_identifier(where_col)
        row = self.fetch_one(
            f"SELECT * FROM {table} WHERE {where_col} = :val",
            {"val": where_val},
        )
        if row is None:
            raise AssertionError(
                f"Expected row in '{table}' where {where_col}={where_val}, found none."
            )
        for col, expected in (expected_fields or {}).items():
            if col not in row:
                raise AssertionError(f"SQL schema drift: column '{col}' missing in '{table}'.")
            if row[col] != expected:
                raise AssertionError(
                    f"SQL mismatch on {table}.{col}: expected {expected!r}, got {row[col]!r}"
                )
        return row

    def get_table_columns(self, table: str) -> list[str]:
        """Inspect table columns for schema drift detection."""
        inspector = inspect(self.engine)
        return [col["name"] for col in inspector.get_columns(table)]

    @staticmethod
    def _assert_valid_identifier(name: str) -> None:
        if not name.replace("_", "").isalnum():
            raise ValueError(f"Unsafe SQL identifier: {name!r}")

    def dispose(self) -> None:
        self.engine.dispose()

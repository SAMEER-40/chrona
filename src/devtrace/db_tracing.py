"""Database query tracing hooks.

Provides wrappers for DB-API 2.0 connections (PEP 249) that automatically
record a trace span for every ``execute`` / ``executemany`` call.

Includes a convenience helper for :mod:`sqlite3` and a generic wrapper
that works with any DB-API 2.0 compatible driver (psycopg2, mysql-connector,
etc.).
"""

from __future__ import annotations

import sqlite3
from typing import Any, Iterable, Sequence

from devtrace.tracer import Tracer, get_global_tracer


class TracedCursor:
    """Wrapper around a DB-API 2.0 cursor that traces query execution."""

    def __init__(
        self,
        cursor: Any,
        tracer: Tracer | None = None,
        *,
        db_label: str = "db",
    ) -> None:
        self._cursor = cursor
        self._tracer = tracer or get_global_tracer()
        self._db_label = db_label

    # -- traced operations ------------------------------------------------- #

    def execute(self, sql: str, parameters: Any = ()) -> TracedCursor:
        span = self._tracer.start_span(
            self._span_name(sql), category="db",
        )
        try:
            self._cursor.execute(sql, parameters)
        finally:
            span.finish(sql=sql)
        return self

    def executemany(
        self, sql: str, seq_of_parameters: Iterable[Any],
    ) -> TracedCursor:
        span = self._tracer.start_span(
            self._span_name(sql), category="db",
        )
        try:
            self._cursor.executemany(sql, seq_of_parameters)
        finally:
            span.finish(sql=sql)
        return self

    # -- pass-through ------------------------------------------------------ #

    def fetchone(self) -> Any:
        return self._cursor.fetchone()

    def fetchall(self) -> list[Any]:
        return self._cursor.fetchall()

    def fetchmany(self, size: int | None = None) -> list[Any]:
        if size is None:
            return self._cursor.fetchmany()
        return self._cursor.fetchmany(size)

    def close(self) -> None:
        self._cursor.close()

    @property
    def description(self) -> Any:
        return self._cursor.description

    @property
    def rowcount(self) -> int:
        return self._cursor.rowcount

    @property
    def lastrowid(self) -> int | None:
        return self._cursor.lastrowid

    def __iter__(self) -> Any:
        return iter(self._cursor)

    def __enter__(self) -> TracedCursor:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    # -- helpers ----------------------------------------------------------- #

    def _span_name(self, sql: str) -> str:
        """Derive a short span name from the SQL statement."""
        keyword = sql.strip().split(None, 1)[0].upper() if sql.strip() else "SQL"
        return f"{self._db_label}:{keyword}"


class TracedConnection:
    """Wrapper around a DB-API 2.0 connection that returns :class:`TracedCursor` instances."""

    def __init__(
        self,
        connection: Any,
        tracer: Tracer | None = None,
        *,
        db_label: str = "db",
    ) -> None:
        self._conn = connection
        self._tracer = tracer or get_global_tracer()
        self._db_label = db_label

    def cursor(self, *args: Any, **kwargs: Any) -> TracedCursor:
        raw = self._conn.cursor(*args, **kwargs)
        return TracedCursor(raw, tracer=self._tracer, db_label=self._db_label)

    def commit(self) -> None:
        self._conn.commit()

    def rollback(self) -> None:
        self._conn.rollback()

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> TracedConnection:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


# -- convenience helpers --------------------------------------------------- #


def traced_sqlite3(
    database: str,
    tracer: Tracer | None = None,
    **kwargs: Any,
) -> TracedConnection:
    """Open a :mod:`sqlite3` connection wrapped with tracing.

    This is a drop-in replacement for ``sqlite3.connect()``.
    """
    raw = sqlite3.connect(database, **kwargs)
    return TracedConnection(raw, tracer=tracer, db_label="sqlite")


def wrap_connection(
    connection: Any,
    tracer: Tracer | None = None,
    *,
    db_label: str = "db",
) -> TracedConnection:
    """Wrap any existing DB-API 2.0 connection with tracing."""
    return TracedConnection(connection, tracer=tracer, db_label=db_label)

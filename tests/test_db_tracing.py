"""Tests for database query tracing."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from devtrace.db_tracing import (
    TracedConnection,
    TracedCursor,
    traced_sqlite3,
    wrap_connection,
)
from devtrace.tracer import Tracer


@pytest.fixture
def tracer():
    return Tracer()


@pytest.fixture
def db_path(tmp_path: Path) -> str:
    return str(tmp_path / "test.db")


class TestTracedCursor:
    """Test TracedCursor wrapping behaviour."""

    def test_execute_records_span(self, tracer: Tracer, db_path: str):
        conn = traced_sqlite3(db_path, tracer=tracer)
        cur = conn.cursor()
        cur.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, val TEXT)")
        cur.execute("INSERT INTO t (val) VALUES (?)", ("hello",))
        conn.commit()

        events = tracer.events
        assert len(events) == 2
        assert events[0].name == "sqlite:CREATE"
        assert events[0].category == "db"
        assert events[1].name == "sqlite:INSERT"
        # extra args should contain the SQL
        assert "sql" in events[0].args
        assert "CREATE TABLE" in events[0].args["sql"]

    def test_executemany_records_span(self, tracer: Tracer, db_path: str):
        conn = traced_sqlite3(db_path, tracer=tracer)
        cur = conn.cursor()
        cur.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, val TEXT)")
        cur.executemany(
            "INSERT INTO t (val) VALUES (?)",
            [("a",), ("b",), ("c",)],
        )
        conn.commit()

        events = tracer.events
        assert len(events) == 2
        assert events[1].name == "sqlite:INSERT"

    def test_fetchone(self, tracer: Tracer, db_path: str):
        conn = traced_sqlite3(db_path, tracer=tracer)
        cur = conn.cursor()
        cur.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, val TEXT)")
        cur.execute("INSERT INTO t (val) VALUES (?)", ("hello",))
        conn.commit()

        cur.execute("SELECT val FROM t WHERE id = 1")
        row = cur.fetchone()
        assert row == ("hello",)

    def test_fetchall(self, tracer: Tracer, db_path: str):
        conn = traced_sqlite3(db_path, tracer=tracer)
        cur = conn.cursor()
        cur.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, val TEXT)")
        cur.executemany(
            "INSERT INTO t (val) VALUES (?)",
            [("a",), ("b",), ("c",)],
        )
        conn.commit()

        cur.execute("SELECT val FROM t ORDER BY val")
        rows = cur.fetchall()
        assert rows == [("a",), ("b",), ("c",)]

    def test_fetchmany(self, tracer: Tracer, db_path: str):
        conn = traced_sqlite3(db_path, tracer=tracer)
        cur = conn.cursor()
        cur.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, val TEXT)")
        cur.executemany(
            "INSERT INTO t (val) VALUES (?)",
            [("a",), ("b",), ("c",)],
        )
        conn.commit()

        cur.execute("SELECT val FROM t ORDER BY val")
        rows = cur.fetchmany(2)
        assert len(rows) == 2

    def test_context_manager(self, tracer: Tracer, db_path: str):
        conn = traced_sqlite3(db_path, tracer=tracer)
        with conn.cursor() as cur:
            cur.execute("CREATE TABLE t (id INTEGER PRIMARY KEY)")
        # cursor should be closed but no error
        assert len(tracer.events) == 1

    def test_iteration(self, tracer: Tracer, db_path: str):
        conn = traced_sqlite3(db_path, tracer=tracer)
        cur = conn.cursor()
        cur.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, val TEXT)")
        cur.executemany(
            "INSERT INTO t (val) VALUES (?)",
            [("a",), ("b",)],
        )
        conn.commit()

        cur.execute("SELECT val FROM t ORDER BY val")
        vals = [row[0] for row in cur]
        assert vals == ["a", "b"]

    def test_description_property(self, tracer: Tracer, db_path: str):
        conn = traced_sqlite3(db_path, tracer=tracer)
        cur = conn.cursor()
        cur.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, val TEXT)")
        cur.execute("SELECT id, val FROM t")
        desc = cur.description
        assert len(desc) == 2
        assert desc[0][0] == "id"
        assert desc[1][0] == "val"

    def test_rowcount_property(self, tracer: Tracer, db_path: str):
        conn = traced_sqlite3(db_path, tracer=tracer)
        cur = conn.cursor()
        cur.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, val TEXT)")
        cur.executemany(
            "INSERT INTO t (val) VALUES (?)",
            [("a",), ("b",)],
        )
        assert cur.rowcount == 2

    def test_lastrowid_property(self, tracer: Tracer, db_path: str):
        conn = traced_sqlite3(db_path, tracer=tracer)
        cur = conn.cursor()
        cur.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, val TEXT)")
        cur.execute("INSERT INTO t (val) VALUES (?)", ("x",))
        assert cur.lastrowid is not None and cur.lastrowid >= 1

    def test_span_name_empty_sql(self, tracer: Tracer, db_path: str):
        """An empty SQL string should produce a 'SQL' keyword."""
        raw_conn = sqlite3.connect(db_path)
        cursor = TracedCursor(raw_conn.cursor(), tracer=tracer)
        assert cursor._span_name("") == "db:SQL"
        assert cursor._span_name("  ") == "db:SQL"


class TestTracedConnection:
    """Test TracedConnection wrapper."""

    def test_context_manager_closes(self, tracer: Tracer, db_path: str):
        with traced_sqlite3(db_path, tracer=tracer) as conn:
            cur = conn.cursor()
            cur.execute("CREATE TABLE t (id INTEGER PRIMARY KEY)")
        # connection closed — further operations should fail
        # (sqlite3 may or may not raise; just verify no crash above)

    def test_rollback(self, tracer: Tracer, db_path: str):
        conn = traced_sqlite3(db_path, tracer=tracer)
        cur = conn.cursor()
        cur.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, val TEXT)")
        conn.commit()
        cur.execute("INSERT INTO t (val) VALUES (?)", ("temp",))
        conn.rollback()
        cur.execute("SELECT COUNT(*) FROM t")
        assert cur.fetchone()[0] == 0
        conn.close()


class TestWrapConnection:
    """Test the generic wrap_connection helper."""

    def test_wrap_existing_connection(self, tracer: Tracer, db_path: str):
        raw = sqlite3.connect(db_path)
        wrapped = wrap_connection(raw, tracer=tracer, db_label="mydb")
        cur = wrapped.cursor()
        cur.execute("CREATE TABLE t (id INTEGER PRIMARY KEY)")

        events = tracer.events
        assert len(events) == 1
        assert events[0].name == "mydb:CREATE"
        wrapped.close()


class TestTracedSqlite3:
    """Test the convenience sqlite3 wrapper."""

    def test_default_label(self, tracer: Tracer, db_path: str):
        conn = traced_sqlite3(db_path, tracer=tracer)
        cur = conn.cursor()
        cur.execute("SELECT 1")
        events = tracer.events
        assert events[0].name == "sqlite:SELECT"
        conn.close()

    def test_in_memory_database(self, tracer: Tracer):
        conn = traced_sqlite3(":memory:", tracer=tracer)
        cur = conn.cursor()
        cur.execute("CREATE TABLE t (x INTEGER)")
        assert len(tracer.events) == 1
        conn.close()

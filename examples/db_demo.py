"""Example: Database query tracing with devtrace.

This demo shows how to use devtrace to trace sqlite3 queries.
Run with: devtrace run examples/db_demo.py
"""

from devtrace import trace
from devtrace.db_tracing import traced_sqlite3
from devtrace.exporter import write_trace_file
from devtrace.tracer import Tracer


def main():
    tracer = Tracer()
    conn = traced_sqlite3(":memory:", tracer=tracer)

    @trace(tracer=tracer)
    def setup_schema():
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL
            )
        """)
        conn.commit()

    @trace(tracer=tracer)
    def insert_users():
        cur = conn.cursor()
        users = [
            ("Alice", "alice@example.com"),
            ("Bob", "bob@example.com"),
            ("Charlie", "charlie@example.com"),
        ]
        cur.executemany("INSERT INTO users (name, email) VALUES (?, ?)", users)
        conn.commit()

    @trace(tracer=tracer)
    def query_users():
        cur = conn.cursor()
        cur.execute("SELECT id, name, email FROM users ORDER BY name")
        rows = cur.fetchall()
        for row in rows:
            print(f"  User {row[0]}: {row[1]} <{row[2]}>")
        return rows

    setup_schema()
    insert_users()
    print("Users in database:")
    users = query_users()

    conn.close()

    # Export the trace
    events = tracer.events
    out = write_trace_file(events, "db_trace.json")
    print(f"\nWrote {len(events)} trace events to {out}")
    print("Open with: devtrace view db_trace.json")


if __name__ == "__main__":
    main()

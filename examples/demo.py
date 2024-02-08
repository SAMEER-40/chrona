"""
Minimal example demonstrating devtrace function tracing.

Run with:
    devtrace run examples/demo.py

Then open the generated ``trace.json`` in https://ui.perfetto.dev/
"""

import time

from devtrace import trace


@trace
def fetch_user(user_id: int) -> dict:
    """Simulate a database lookup."""
    time.sleep(0.05)
    return {"id": user_id, "name": "Alice"}


@trace
def fetch_orders(user_id: int) -> list[dict]:
    """Simulate fetching order history."""
    time.sleep(0.08)
    return [{"order_id": 1, "total": 42.0}, {"order_id": 2, "total": 17.5}]


@trace
def compute_summary(user: dict, orders: list[dict]) -> dict:
    """Derive a summary from user + orders."""
    time.sleep(0.02)
    return {
        "user": user["name"],
        "order_count": len(orders),
        "total_spent": sum(o["total"] for o in orders),
    }


@trace
def build_dashboard(user_id: int) -> dict:
    """Top-level function that orchestrates nested calls."""
    user = fetch_user(user_id)
    orders = fetch_orders(user_id)
    summary = compute_summary(user, orders)
    return summary


if __name__ == "__main__":
    result = build_dashboard(user_id=1)
    print("Dashboard result:", result)

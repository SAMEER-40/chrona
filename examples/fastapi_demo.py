"""Example: FastAPI integration with devtrace.

This demo shows how to use the DevTraceMiddleware with FastAPI.

Requirements:
    pip install devtrace[fastapi]

Run with:
    uvicorn examples.fastapi_demo:app --reload

Then make some requests:
    curl http://localhost:8000/
    curl http://localhost:8000/items/42
    curl -X POST http://localhost:8000/items -d '{"name": "Widget"}'

After stopping the server, view the trace:
    devtrace view trace.json
"""

import asyncio
import atexit

from devtrace import trace
from devtrace.exporter import write_trace_file
from devtrace.tracer import get_global_tracer

try:
    from fastapi import FastAPI
    from devtrace.integrations.fastapi import DevTraceMiddleware
except ImportError:
    print("This example requires FastAPI. Install with: pip install devtrace[fastapi]")
    raise SystemExit(1)


app = FastAPI(title="devtrace FastAPI Demo")
app.add_middleware(DevTraceMiddleware)

# Sample in-memory store
items: dict[int, dict] = {}
_next_id = 1


@app.get("/")
@trace
async def root():
    return {"message": "Welcome to the devtrace FastAPI demo"}


@app.get("/items/{item_id}")
@trace
async def get_item(item_id: int):
    if item_id in items:
        return items[item_id]
    return {"error": "not found"}, 404


@app.post("/items")
@trace
async def create_item(name: str = "unnamed"):
    global _next_id
    item = {"id": _next_id, "name": name}
    items[_next_id] = item
    _next_id += 1
    # Simulate some async work
    await asyncio.sleep(0.01)
    return item


@app.get("/slow")
@trace
async def slow_endpoint():
    """Simulate a slow endpoint for demonstrating trace timelines."""
    await asyncio.sleep(0.1)
    return {"status": "done"}


def _save_trace():
    """Save the trace file when the server shuts down."""
    tracer = get_global_tracer()
    events = tracer.events
    if events:
        out = write_trace_file(events, "trace.json")
        print(f"devtrace: wrote {len(events)} events to {out}")


atexit.register(_save_trace)

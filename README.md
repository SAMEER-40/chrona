# devtrace

Lightweight function tracing with Chrome DevTools timeline export.

## Overview

devtrace instruments your Python functions to capture execution timelines. It records call order, duration, nested function stacks, async tasks, and database queries, then outputs a structured `.json` trace viewable in Chrome DevTools, Perfetto UI, or the built-in browser viewer.

## Installation

```bash
pip install devtrace
```

With optional FastAPI integration:

```bash
pip install devtrace[fastapi]
```

For development (includes pytest and test dependencies):

```bash
pip install devtrace[dev]
```

## Quick Start

```python
from devtrace import trace

@trace
def my_function():
    ...

my_function()
```

Run your script with tracing:

```bash
devtrace run my_script.py
```

Open the generated trace in the built-in viewer:

```bash
devtrace view trace.json
```

Or open `trace.json` in [Perfetto UI](https://ui.perfetto.dev/) or `chrome://tracing`.

## Decorator Options

```python
from devtrace import trace

# Bare usage
@trace
def func(): ...

# Custom name and category
@trace(name="db_lookup", category="db")
def query_user(user_id): ...

# Works with async functions
@trace
async def fetch_data(): ...
```

## Programmatic API

```python
from devtrace.tracer import Tracer

tracer = Tracer()
span = tracer.start_span("my_operation")
# ... do work ...
event = span.finish()

# Or as a context manager
with tracer.start_span("another_op") as span:
    # ... do work ...
    pass

# Extra metadata on finish
span = tracer.start_span("query", category="db")
result = run_query()
span.finish(rows=len(result), sql="SELECT ...")
```

## Global Tracer

A process-wide singleton tracer is used by default:

```python
from devtrace import get_global_tracer

tracer = get_global_tracer()  # always the same instance
```

## CLI

```bash
# Run a script and generate trace.json
devtrace run my_app.py

# Custom output path (note: -o must come before the script)
devtrace run -o custom_trace.json my_app.py

# Pass arguments to the script
devtrace run my_app.py --flag value

# Open a trace in the built-in browser viewer
devtrace view trace.json

# Specify a port for the viewer
devtrace view trace.json -p 8080
```

## Async Event Loop Tracing

Automatically trace all `asyncio.create_task()` calls:

```python
import asyncio
from devtrace import patch_event_loop, unpatch_event_loop

async def main():
    patch_event_loop()

    # All tasks created after this are automatically traced
    await asyncio.create_task(some_coroutine())

    unpatch_event_loop()

asyncio.run(main())
```

## Database Query Tracing

Trace sqlite3 queries (or any DB-API 2.0 connection):

```python
from devtrace.db_tracing import traced_sqlite3, wrap_connection

# Drop-in replacement for sqlite3.connect()
conn = traced_sqlite3("app.db")
cur = conn.cursor()
cur.execute("SELECT * FROM users")  # traced automatically

# Generic wrapper for any DB-API 2.0 connection
import psycopg2
raw_conn = psycopg2.connect(...)
conn = wrap_connection(raw_conn, db_label="postgres")
```

## FastAPI / ASGI Middleware

Trace every HTTP request automatically:

```python
from fastapi import FastAPI
from devtrace.integrations.fastapi import DevTraceMiddleware

app = FastAPI()
app.add_middleware(DevTraceMiddleware)
```

Each request span captures `http.method`, `http.path`, and `http.status_code`.

## Browser Viewer

The built-in viewer renders a canvas-based timeline waterfall with:

- Zoom and pan navigation
- Color-coded categories (function, async_task, db, http)
- Hover tooltips with timing details

```bash
devtrace view trace.json
```

## Output Format

The output follows the [Chrome Trace Event Format](https://docs.google.com/document/d/1CvAClvFfyA5R-PhYUmn5OOQtYMH4h6I0nSsKchNAySU) using Complete Events (`ph: "X"`):

```json
{
  "traceEvents": [
    {
      "name": "build_dashboard",
      "cat": "function",
      "ph": "X",
      "ts": 6.2,
      "dur": 150610.1,
      "pid": 12345,
      "tid": 34860,
      "args": {"depth": 0}
    }
  ],
  "displayTimeUnit": "ms"
}
```

## Running Tests

```bash
pip install devtrace[dev]
pytest
```

## License

MIT

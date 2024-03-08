# devtrace

Lightweight function tracing with Chrome DevTools timeline export.

## Overview

devtrace instruments your Python functions to capture execution timelines. It records call order, duration, nested function stacks, and async gaps, then outputs a structured `.json` trace viewable in Chrome DevTools or Perfetto UI.

## Installation

```bash
pip install -e .
```

## Quick Start

```python
from devtrace import trace

@trace
def my_function():
    ...
```

Run your script with tracing:

```bash
devtrace run my_script.py
```

Open the generated `trace.json` in [Perfetto UI](https://ui.perfetto.dev/) or `chrome://tracing`.

## Decorator Options

```python
# Bare usage
@trace
def func(): ...

# Custom name and category
@trace(name="db_lookup", category="db")
def query_user(user_id): ...

# Works with async
@trace
async def fetch_data(): ...
```

## Programmatic API

```python
from devtrace.tracer import Tracer

tracer = Tracer()
span = tracer.start_span("my_operation")
# ... do work ...
span.finish()

# Or as a context manager
with tracer.start_span("another_op"):
    # ... do work ...
    pass
```

## CLI

```bash
# Run a script and generate trace.json
devtrace run my_app.py

# Custom output path
devtrace run my_app.py -o custom_trace.json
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
      "pid": 1,
      "tid": 34860,
      "args": {"depth": 0}
    }
  ],
  "displayTimeUnit": "ms"
}
```

## Running Tests

```bash
pip install pytest
pytest tests/
```

## License

MIT

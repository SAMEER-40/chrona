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

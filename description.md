# chrona

## Core idea
A lightweight library that records a timeline of function calls, async tasks, and database queries, then visualizes them like a Chrome DevTools performance trace.

## What this really means
Developers often struggle to understand why their code is slow or how async tasks are ordered during execution. DevTrace instruments functions and runtime events to capture execution timelines. It records the order of calls, duration of operations, nested function stacks, and asynchronous gaps, then outputs a structured `.json` trace that can be explored through a browser-based visualization.

## Key deliverables
- Core instrumentation library (Python / Node.js)
- Decorator / wrapper system to trace functions
- Async runtime and event loop tracing
- Database query tracing hooks
- CLI command: `devtrace run app.py`
- Browser UI showing a timeline waterfall visualization
- Export traces in Chrome Trace Event format

## Milestones
1. Implement function decorator-based tracing
2. Add async event loop tracing support
3. Design and implement timeline JSON trace format
4. Build minimal browser-based trace viewer
5. Publish package to PyPI / npm
6. Provide integrations for FastAPI and Express

## Success metrics
- Developers adopt it to debug slow endpoints
- 500+ installs within the first few months
- GitHub issues showing real-world debugging use cases

## Technical skills
Runtime instrumentation, async runtime internals, performance profiling, JSON trace formats, lightweight frontend visualization.

## Impact
DevTrace helps developers visually understand runtime behavior and execution flow, bringing DevTools-style timeline debugging to backend applications.
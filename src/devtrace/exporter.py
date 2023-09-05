"""Export trace events to Chrome Trace Event Format (JSON).

The output conforms to the *Trace Event Format* consumed by
``chrome://tracing`` and https://ui.perfetto.dev/.

Reference: https://docs.google.com/document/d/1CvAClvFfyA5R-PhYUmn5OOQtYMH4h6I0nSsKchNAySU
"""

from __future__ import annotations

import json
from typing import Any, Sequence

from devtrace.tracer import TraceEvent


def events_to_chrome_json(events: Sequence[TraceEvent]) -> list[dict[str, Any]]:
    """
    Convert internal ``TraceEvent`` objects to Chrome Trace Event dicts.

    Each event is emitted as a *Complete Event* (``ph: "X"``), which is the
    most compact representation for spans with a known duration.
    """
    chrome_events: list[dict[str, Any]] = []
    for ev in events:
        chrome_events.append({
            "name": ev.name,
            "cat": ev.category,
            "ph": "X",  # Complete event
            "ts": ev.start_us,
            "dur": ev.duration_us,
            "pid": ev.process_id,
            "tid": ev.thread_id,
            "args": {
                "depth": ev.depth,
                **ev.args,
            },
        })
    return chrome_events

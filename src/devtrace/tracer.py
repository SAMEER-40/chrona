"""Core tracer engine that collects and manages trace events."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class TraceEvent:
    """A single recorded span in the execution timeline."""

    name: str
    category: str
    start_us: float  # microseconds since trace start
    end_us: float
    duration_us: float
    depth: int
    process_id: int
    thread_id: int
    args: dict[str, Any] = field(default_factory=dict)

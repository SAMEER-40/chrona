"""Core tracer engine that collects and manages trace events."""

from __future__ import annotations

import threading
import time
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


class Tracer:
    """
    Central collector for trace events.

    Maintains a thread-local call stack to track nesting depth and records
    completed events into a thread-safe list.
    """

    def __init__(self) -> None:
        self._events: list[TraceEvent] = []
        self._lock = threading.Lock()
        self._local = threading.local()
        self._epoch: float | None = None  # set on first event

    def _ensure_epoch(self) -> float:
        if self._epoch is None:
            self._epoch = time.perf_counter()
        return self._epoch

    def _get_depth(self) -> int:
        return getattr(self._local, "depth", 0)

    @property
    def events(self) -> list[TraceEvent]:
        """Return a snapshot of all recorded events (oldest first)."""
        with self._lock:
            return list(self._events)

    def reset(self) -> None:
        """Discard all recorded events and reset the epoch."""
        with self._lock:
            self._events.clear()
        self._epoch = None
        self._local.depth = 0

"""Core tracer engine that collects and manages trace events."""

from __future__ import annotations

import os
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

    Typical usage is through the module-level singleton returned by
    ``get_global_tracer()``, but independent instances can be created for
    isolation (e.g. testing).
    """

    def __init__(self) -> None:
        self._events: list[TraceEvent] = []
        self._lock = threading.Lock()
        self._local = threading.local()
        self._epoch: float | None = None  # set on first event

    # -- internal helpers -------------------------------------------------- #

    def _ensure_epoch(self) -> float:
        """Return the trace epoch, initialising it atomically if needed."""
        with self._lock:
            if self._epoch is None:
                self._epoch = time.perf_counter()
            return self._epoch

    def _get_depth(self) -> int:
        return getattr(self._local, "depth", 0)

    def _push(self) -> int:
        depth = self._get_depth()
        self._local.depth = depth + 1
        return depth

    def _pop(self) -> None:
        self._local.depth = max(self._get_depth() - 1, 0)

    # -- public API -------------------------------------------------------- #

    def start_span(self, name: str, category: str = "function") -> Span:
        """Begin a new span and return a handle to close it later."""
        epoch = self._ensure_epoch()
        depth = self._push()
        start = time.perf_counter()
        return Span(tracer=self, name=name, category=category,
                     start=start, epoch=epoch, depth=depth)

    def _record(self, event: TraceEvent) -> None:
        with self._lock:
            self._events.append(event)
        self._pop()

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
        # depth is thread-local; only reset for the current thread
        self._local.depth = 0


class Span:
    """Context-manager handle returned by :meth:`Tracer.start_span`.

    Use :meth:`finish` to end the span manually, or use the ``with``
    statement for automatic cleanup::

        with tracer.start_span("work") as span:
            ...
    """

    __slots__ = ("_tracer", "_name", "_category", "_start",
                 "_epoch", "_depth")

    def __init__(self, tracer: Tracer, name: str, category: str,
                 start: float, epoch: float, depth: int) -> None:
        self._tracer = tracer
        self._name = name
        self._category = category
        self._start = start
        self._epoch = epoch
        self._depth = depth

    def finish(self, **extra_args: Any) -> TraceEvent:
        """End the span and record the completed event."""
        end = time.perf_counter()
        start_us = (self._start - self._epoch) * 1_000_000
        end_us = (end - self._epoch) * 1_000_000
        event = TraceEvent(
            name=self._name,
            category=self._category,
            start_us=start_us,
            end_us=end_us,
            duration_us=end_us - start_us,
            depth=self._depth,
            process_id=os.getpid(),
            thread_id=threading.get_ident(),
            args=extra_args,
        )
        self._tracer._record(event)
        return event

    def __enter__(self) -> Span:
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.finish()


# -- module-level singleton ------------------------------------------------ #

_global_tracer: Tracer | None = None
_tracer_lock = threading.Lock()


def get_global_tracer() -> Tracer:
    """Return (and lazily create) the process-wide tracer instance."""
    global _global_tracer
    if _global_tracer is None:
        with _tracer_lock:
            if _global_tracer is None:
                _global_tracer = Tracer()
    return _global_tracer


def reset_global_tracer() -> None:
    """Replace the global tracer with a fresh instance (useful in tests)."""
    global _global_tracer
    with _tracer_lock:
        _global_tracer = Tracer()

"""Async event-loop tracing utilities.

Provides helpers to instrument ``asyncio`` tasks so that every coroutine
scheduled on the loop is automatically traced without manual decoration.
"""

from __future__ import annotations

import asyncio
import functools
from typing import Any, Coroutine

from devtrace.tracer import Tracer, get_global_tracer


def patch_event_loop(tracer: Tracer | None = None) -> None:
    """
    Monkey-patch the running event loop's ``create_task`` so that every
    new task is wrapped in a trace span.

    Call this once at startup (after ``asyncio.get_event_loop()`` is
    available) to get automatic async coverage.
    """
    t = tracer or get_global_tracer()
    loop = asyncio.get_event_loop()
    original_create_task = loop.create_task

    def _traced_create_task(
        coro: Coroutine[Any, Any, Any],
        *,
        name: str | None = None,
        **kwargs: Any,
    ) -> asyncio.Task[Any]:
        task_name = name or getattr(coro, "__qualname__", str(coro))

        @functools.wraps(coro)  # type: ignore[arg-type]
        async def wrapper() -> Any:
            span = t.start_span(task_name, category="async_task")
            try:
                return await coro
            finally:
                span.finish()

        return original_create_task(wrapper(), name=name, **kwargs)

    loop.create_task = _traced_create_task  # type: ignore[assignment]


def unpatch_event_loop() -> None:
    """Restore the original ``create_task`` if it was patched."""
    loop = asyncio.get_event_loop()
    if hasattr(loop.create_task, "__wrapped__"):
        loop.create_task = loop.create_task.__wrapped__  # type: ignore[attr-defined]

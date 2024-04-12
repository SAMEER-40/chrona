"""Async event-loop tracing utilities.

Provides helpers to instrument ``asyncio`` tasks so that every coroutine
scheduled on the loop is automatically traced without manual decoration.
"""

from __future__ import annotations

import asyncio
from typing import Any, Coroutine

from devtrace.tracer import Tracer, get_global_tracer

_ORIGINAL_ATTR = "_devtrace_original_create_task"


def patch_event_loop(tracer: Tracer | None = None) -> None:
    """
    Monkey-patch the running event loop's ``create_task`` so that every
    new task is wrapped in a trace span.

    Must be called from within an async context (i.e. while a loop is
    running).  Call :func:`unpatch_event_loop` to reverse the patch.
    """
    t = tracer or get_global_tracer()
    loop = asyncio.get_running_loop()
    original_create_task = loop.create_task

    # Guard against double-patching
    if hasattr(loop, _ORIGINAL_ATTR):
        return

    def _traced_create_task(
        coro: Coroutine[Any, Any, Any],
        *,
        name: str | None = None,
        **kwargs: Any,
    ) -> asyncio.Task[Any]:
        task_name = name or getattr(coro, "__qualname__", str(coro))

        async def wrapper() -> Any:
            span = t.start_span(task_name, category="async_task")
            try:
                return await coro
            finally:
                span.finish()

        return original_create_task(wrapper(), name=name, **kwargs)

    # Stash the original so unpatch can restore it
    setattr(loop, _ORIGINAL_ATTR, original_create_task)
    loop.create_task = _traced_create_task  # type: ignore[assignment]


def unpatch_event_loop() -> None:
    """Restore the original ``create_task`` if it was patched."""
    loop = asyncio.get_running_loop()
    original = getattr(loop, _ORIGINAL_ATTR, None)
    if original is not None:
        loop.create_task = original  # type: ignore[assignment]
        delattr(loop, _ORIGINAL_ATTR)

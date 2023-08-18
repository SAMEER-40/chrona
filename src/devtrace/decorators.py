"""Decorator API for tracing sync and async functions."""

from __future__ import annotations

import asyncio
import functools
import inspect
from typing import Any, Callable, TypeVar, overload

from devtrace.tracer import Tracer, get_global_tracer

F = TypeVar("F", bound=Callable[..., Any])


@overload
def trace(func: F) -> F: ...


@overload
def trace(
    *,
    name: str | None = None,
    category: str = "function",
    tracer: Tracer | None = None,
) -> Callable[[F], F]: ...


def trace(
    func: F | None = None,
    *,
    name: str | None = None,
    category: str = "function",
    tracer: Tracer | None = None,
) -> F | Callable[[F], F]:
    """
    Decorator that records a trace span for every call of the wrapped function.

    Can be used bare (``@trace``) or with arguments
    (``@trace(name="custom", category="db")``).

    Works transparently on both sync and async functions.
    """

    def decorator(fn: F) -> F:
        span_name = name or fn.__qualname__

        if asyncio.iscoroutinefunction(fn):
            @functools.wraps(fn)
            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                t = tracer or get_global_tracer()
                span = t.start_span(span_name, category=category)
                try:
                    return await fn(*args, **kwargs)
                finally:
                    span.finish()

            return async_wrapper  # type: ignore[return-value]

        @functools.wraps(fn)
        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            t = tracer or get_global_tracer()
            span = t.start_span(span_name, category=category)
            try:
                return fn(*args, **kwargs)
            finally:
                span.finish()

        return sync_wrapper  # type: ignore[return-value]

    # Handle bare @trace (no parentheses)
    if func is not None:
        return decorator(func)
    return decorator  # type: ignore[return-value]

"""Decorator API for tracing sync and async functions."""

from __future__ import annotations

import asyncio
import functools
from typing import Any, Callable, TypeVar

from devtrace.tracer import get_global_tracer

F = TypeVar("F", bound=Callable[..., Any])


def trace(func: F) -> F:
    """
    Decorator that records a trace span for every call of the wrapped function.

    Works transparently on both sync and async functions.

    Usage::

        @trace
        def my_function():
            ...

        @trace
        async def my_async_function():
            ...
    """
    span_name = func.__qualname__

    if asyncio.iscoroutinefunction(func):
        @functools.wraps(func)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            tracer = get_global_tracer()
            span = tracer.start_span(span_name, category="function")
            try:
                return await func(*args, **kwargs)
            finally:
                span.finish()

        return async_wrapper  # type: ignore[return-value]

    @functools.wraps(func)
    def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
        tracer = get_global_tracer()
        span = tracer.start_span(span_name, category="function")
        try:
            return func(*args, **kwargs)
        finally:
            span.finish()

    return sync_wrapper  # type: ignore[return-value]

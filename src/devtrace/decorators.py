"""Decorator API for tracing sync functions."""

from __future__ import annotations

import functools
from typing import Any, Callable, TypeVar

from devtrace.tracer import get_global_tracer

F = TypeVar("F", bound=Callable[..., Any])


def trace(func: F) -> F:
    """
    Decorator that records a trace span for every call of the wrapped function.

    Usage::

        @trace
        def my_function():
            ...
    """
    span_name = func.__qualname__

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        tracer = get_global_tracer()
        span = tracer.start_span(span_name, category="function")
        try:
            return func(*args, **kwargs)
        finally:
            span.finish()

    return wrapper  # type: ignore[return-value]

"""Tests for the global tracer singleton and additional decorator paths."""

from __future__ import annotations

import asyncio
import threading

import pytest

from devtrace.tracer import (
    Tracer,
    Span,
    TraceEvent,
    get_global_tracer,
    reset_global_tracer,
)
from devtrace.decorators import trace


@pytest.fixture(autouse=True)
def _fresh_global():
    """Reset the global tracer before and after each test."""
    reset_global_tracer()
    yield
    reset_global_tracer()


class TestGlobalTracer:
    """Tests for the global tracer singleton."""

    def test_returns_same_instance(self):
        a = get_global_tracer()
        b = get_global_tracer()
        assert a is b

    def test_reset_creates_new_instance(self):
        a = get_global_tracer()
        reset_global_tracer()
        b = get_global_tracer()
        assert a is not b

    def test_thread_safe_singleton(self):
        """Multiple threads should get the same tracer instance."""
        results: list[Tracer] = []
        barrier = threading.Barrier(4)

        def get_tracer():
            barrier.wait()
            results.append(get_global_tracer())

        threads = [threading.Thread(target=get_tracer) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert all(r is results[0] for r in results)


class TestSpan:
    """Tests for the Span public API."""

    def test_finish_returns_trace_event(self):
        tracer = Tracer()
        span = tracer.start_span("op")
        event = span.finish()
        assert isinstance(event, TraceEvent)
        assert event.name == "op"

    def test_finish_with_extra_args(self):
        tracer = Tracer()
        span = tracer.start_span("op", category="custom")
        event = span.finish(key1="val1", key2=42)
        assert event.args["key1"] == "val1"
        assert event.args["key2"] == 42
        assert event.category == "custom"

    def test_context_manager_records_event(self):
        tracer = Tracer()
        with tracer.start_span("block") as span:
            pass
        events = tracer.events
        assert len(events) == 1
        assert events[0].name == "block"

    def test_duration_is_positive(self):
        tracer = Tracer()
        span = tracer.start_span("op")
        event = span.finish()
        assert event.duration_us > 0

    def test_process_id_is_current(self):
        import os
        tracer = Tracer()
        span = tracer.start_span("op")
        event = span.finish()
        assert event.process_id == os.getpid()

    def test_thread_id_is_current(self):
        tracer = Tracer()
        span = tracer.start_span("op")
        event = span.finish()
        assert event.thread_id == threading.get_ident()


class TestBareTraceDecorator:
    """Additional decorator tests for edge cases."""

    def test_bare_trace_on_method(self):
        """@trace should work on class methods."""
        tracer = Tracer()

        class MyClass:
            @trace(tracer=tracer)
            def method(self):
                return "result"

        obj = MyClass()
        assert obj.method() == "result"
        assert len(tracer.events) == 1

    def test_trace_preserves_return_value(self):
        tracer = Tracer()

        @trace(tracer=tracer)
        def add(a, b):
            return a + b

        assert add(3, 4) == 7

    @pytest.mark.asyncio
    async def test_trace_async_preserves_return(self):
        tracer = Tracer()

        @trace(tracer=tracer)
        async def async_add(a, b):
            return a + b

        result = await async_add(5, 6)
        assert result == 11
        assert len(tracer.events) == 1

    def test_trace_with_exception(self):
        """Span should still be recorded even if the function raises."""
        tracer = Tracer()

        @trace(tracer=tracer)
        def boom():
            raise ValueError("explode")

        with pytest.raises(ValueError, match="explode"):
            boom()

        assert len(tracer.events) == 1

    @pytest.mark.asyncio
    async def test_trace_async_with_exception(self):
        tracer = Tracer()

        @trace(tracer=tracer)
        async def async_boom():
            raise RuntimeError("async explode")

        with pytest.raises(RuntimeError, match="async explode"):
            await async_boom()

        assert len(tracer.events) == 1

"""Unit tests for the @trace decorator."""

import asyncio

from devtrace.decorators import trace
from devtrace.tracer import Tracer


class TestTraceDecorator:
    def test_bare_decorator(self) -> None:
        t = Tracer()

        @trace(tracer=t)
        def add(a: int, b: int) -> int:
            return a + b

        result = add(2, 3)
        assert result == 5
        assert len(t.events) == 1
        assert t.events[0].name == "TestTraceDecorator.test_bare_decorator.<locals>.add"

    def test_custom_name(self) -> None:
        t = Tracer()

        @trace(name="custom_add", tracer=t)
        def add(a: int, b: int) -> int:
            return a + b

        add(1, 2)
        assert t.events[0].name == "custom_add"

    def test_custom_category(self) -> None:
        t = Tracer()

        @trace(category="db", tracer=t)
        def query() -> str:
            return "result"

        query()
        assert t.events[0].category == "db"

    def test_async_function(self) -> None:
        t = Tracer()

        @trace(tracer=t)
        async def async_work() -> int:
            await asyncio.sleep(0.01)
            return 42

        result = asyncio.run(async_work())
        assert result == 42
        assert len(t.events) == 1

    def test_preserves_function_metadata(self) -> None:
        t = Tracer()

        @trace(tracer=t)
        def documented_func() -> None:
            """This is a docstring."""
            pass

        assert documented_func.__doc__ == "This is a docstring."

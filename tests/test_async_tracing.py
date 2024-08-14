"""Tests for async event-loop tracing (patch / unpatch)."""

from __future__ import annotations

import asyncio

import pytest

from devtrace.async_tracing import patch_event_loop, unpatch_event_loop, _ORIGINAL_ATTR
from devtrace.tracer import Tracer


@pytest.fixture
def tracer():
    return Tracer()


class TestPatchEventLoop:
    """Tests for patch_event_loop / unpatch_event_loop."""

    @pytest.mark.asyncio
    async def test_patching_wraps_create_task(self, tracer: Tracer):
        """After patching, create_task should produce traced spans."""
        patch_event_loop(tracer)

        async def simple_coro():
            return 42

        task = asyncio.get_running_loop().create_task(simple_coro())
        result = await task

        assert result == 42
        events = tracer.events
        assert len(events) == 1
        assert events[0].category == "async_task"

        unpatch_event_loop()

    @pytest.mark.asyncio
    async def test_unpatch_restores_original(self, tracer: Tracer):
        loop = asyncio.get_running_loop()

        patch_event_loop(tracer)
        assert hasattr(loop, _ORIGINAL_ATTR)

        unpatch_event_loop()
        assert not hasattr(loop, _ORIGINAL_ATTR)
        # After unpatching, create_task should no longer be the traced version.
        # Verify by creating a task — it should NOT produce a span.
        async def noop():
            return 1

        task = loop.create_task(noop())
        await task
        assert len(tracer.events) == 0

    @pytest.mark.asyncio
    async def test_double_patch_is_noop(self, tracer: Tracer):
        """Calling patch_event_loop twice should not double-wrap."""
        patch_event_loop(tracer)
        loop = asyncio.get_running_loop()
        first_ct = loop.create_task

        patch_event_loop(tracer)
        assert loop.create_task is first_ct  # unchanged

        unpatch_event_loop()

    @pytest.mark.asyncio
    async def test_unpatch_without_patch_is_noop(self):
        """Calling unpatch_event_loop without patching should do nothing."""
        unpatch_event_loop()  # should not raise

    @pytest.mark.asyncio
    async def test_task_name_from_coroutine(self, tracer: Tracer):
        """Span name should be derived from the coroutine qualname."""
        patch_event_loop(tracer)

        async def my_named_coro():
            return 1

        task = asyncio.get_running_loop().create_task(my_named_coro())
        await task

        events = tracer.events
        assert len(events) == 1
        assert "my_named_coro" in events[0].name

        unpatch_event_loop()

    @pytest.mark.asyncio
    async def test_explicit_task_name(self, tracer: Tracer):
        """When name= is passed to create_task, span uses that name."""
        patch_event_loop(tracer)

        async def worker():
            pass

        task = asyncio.get_running_loop().create_task(worker(), name="custom-task")
        await task

        events = tracer.events
        assert len(events) == 1
        # When name is provided, it takes priority over qualname
        assert events[0].name == "custom-task"

        unpatch_event_loop()

    @pytest.mark.asyncio
    async def test_multiple_tasks_traced(self, tracer: Tracer):
        """Multiple concurrent tasks should each get their own span."""
        patch_event_loop(tracer)

        async def work(n: int):
            return n * 2

        tasks = [asyncio.get_running_loop().create_task(work(i)) for i in range(5)]
        results = await asyncio.gather(*tasks)

        assert results == [0, 2, 4, 6, 8]
        assert len(tracer.events) == 5

        unpatch_event_loop()

    @pytest.mark.asyncio
    async def test_exception_in_task_still_traces(self, tracer: Tracer):
        """A task that raises should still record a span."""
        patch_event_loop(tracer)

        async def bad_coro():
            raise ValueError("boom")

        task = asyncio.get_running_loop().create_task(bad_coro())
        with pytest.raises(ValueError, match="boom"):
            await task

        assert len(tracer.events) == 1
        assert tracer.events[0].category == "async_task"

        unpatch_event_loop()

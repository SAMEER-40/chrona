"""Unit tests for the core Tracer and _Span classes."""

import threading
import time

from devtrace.tracer import Tracer


class TestTracer:
    def test_empty_tracer_has_no_events(self) -> None:
        t = Tracer()
        assert t.events == []

    def test_single_span_records_event(self) -> None:
        t = Tracer()
        span = t.start_span("test_func")
        time.sleep(0.01)
        span.finish()

        events = t.events
        assert len(events) == 1
        assert events[0].name == "test_func"
        assert events[0].category == "function"
        assert events[0].duration_us > 0

    def test_nesting_depth_tracking(self) -> None:
        t = Tracer()
        outer = t.start_span("outer")
        inner = t.start_span("inner")
        inner.finish()
        outer.finish()

        events = t.events
        assert len(events) == 2
        inner_ev = next(e for e in events if e.name == "inner")
        outer_ev = next(e for e in events if e.name == "outer")
        assert inner_ev.depth == 1
        assert outer_ev.depth == 0

    def test_context_manager(self) -> None:
        t = Tracer()
        with t.start_span("ctx_span"):
            time.sleep(0.005)

        events = t.events
        assert len(events) == 1
        assert events[0].name == "ctx_span"

    def test_reset_clears_events(self) -> None:
        t = Tracer()
        with t.start_span("a"):
            pass
        assert len(t.events) == 1
        t.reset()
        assert len(t.events) == 0

    def test_thread_safety(self) -> None:
        t = Tracer()
        results: list[int] = []

        def worker(n: int) -> None:
            for i in range(n):
                with t.start_span(f"task_{i}"):
                    time.sleep(0.001)
            results.append(n)

        threads = [threading.Thread(target=worker, args=(5,)) for _ in range(4)]
        for th in threads:
            th.start()
        for th in threads:
            th.join()

        assert len(t.events) == 20  # 4 threads * 5 spans

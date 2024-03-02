"""Unit tests for the Chrome Trace Event exporter."""

import json
from pathlib import Path

from devtrace.exporter import events_to_chrome_json, write_trace_file
from devtrace.tracer import TraceEvent


def _make_event(**kwargs) -> TraceEvent:
    defaults = dict(
        name="test",
        category="function",
        start_us=0.0,
        end_us=100.0,
        duration_us=100.0,
        depth=0,
        process_id=1,
        thread_id=1,
        args={},
    )
    defaults.update(kwargs)
    return TraceEvent(**defaults)


class TestEventsToChrome:
    def test_single_event_format(self) -> None:
        ev = _make_event(name="foo", start_us=10.0, duration_us=50.0)
        result = events_to_chrome_json([ev])
        assert len(result) == 1
        assert result[0]["name"] == "foo"
        assert result[0]["ph"] == "X"
        assert result[0]["ts"] == 10.0
        assert result[0]["dur"] == 50.0

    def test_depth_in_args(self) -> None:
        ev = _make_event(depth=3)
        result = events_to_chrome_json([ev])
        assert result[0]["args"]["depth"] == 3

    def test_empty_events(self) -> None:
        assert events_to_chrome_json([]) == []


class TestWriteTraceFile:
    def test_writes_valid_json(self, tmp_path: Path) -> None:
        ev = _make_event(name="bar")
        out = write_trace_file([ev], tmp_path / "out.json")
        assert out.exists()
        data = json.loads(out.read_text())
        assert "traceEvents" in data
        assert len(data["traceEvents"]) == 1
        assert data["displayTimeUnit"] == "ms"

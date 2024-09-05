"""Tests for the devtrace CLI (``devtrace run`` and ``devtrace view``)."""

from __future__ import annotations

import json
import sys
import textwrap
from pathlib import Path
from unittest import mock

import pytest

from devtrace.cli import main, _build_parser
from devtrace.tracer import reset_global_tracer


@pytest.fixture(autouse=True)
def _fresh_tracer():
    """Reset the global tracer before each test."""
    reset_global_tracer()
    yield
    reset_global_tracer()


class TestBuildParser:
    """Verify the argparse structure."""

    def test_run_subcommand_defaults(self):
        parser = _build_parser()
        args = parser.parse_args(["run", "script.py"])
        assert args.command == "run"
        assert args.script == "script.py"
        assert args.output == "trace.json"
        assert args.script_args == []

    def test_run_with_output(self):
        parser = _build_parser()
        # -o must come before the script (REMAINDER eats everything after it)
        args = parser.parse_args(["run", "-o", "out.json", "script.py"])
        assert args.output == "out.json"

    def test_run_with_script_args(self):
        parser = _build_parser()
        args = parser.parse_args(["run", "script.py", "--", "--foo", "bar"])
        # REMAINDER captures everything after the last positional
        assert "--foo" in args.script_args
        assert "bar" in args.script_args

    def test_view_subcommand_defaults(self):
        parser = _build_parser()
        args = parser.parse_args(["view"])
        assert args.command == "view"
        assert args.trace_file == "trace.json"
        assert args.port == 0

    def test_view_with_file_and_port(self):
        parser = _build_parser()
        args = parser.parse_args(["view", "my_trace.json", "-p", "8080"])
        assert args.trace_file == "my_trace.json"
        assert args.port == 8080

    def test_no_subcommand_exits(self):
        with pytest.raises(SystemExit) as exc_info:
            main([])
        assert exc_info.value.code == 1


class TestRunCommand:
    """Test ``devtrace run`` behaviour."""

    def test_missing_script_exits(self, tmp_path: Path):
        """Non-existent script path should print an error and exit 1."""
        missing = tmp_path / "nope.py"
        with pytest.raises(SystemExit) as exc_info:
            main(["run", str(missing)])
        assert exc_info.value.code == 1

    def test_no_events_exits_with_code_1(self, tmp_path: Path):
        """A script that produces zero trace events should exit 1."""
        script = tmp_path / "empty.py"
        script.write_text("x = 1 + 1\n")
        with pytest.raises(SystemExit) as exc_info:
            main(["run", str(script)])
        assert exc_info.value.code == 1

    def test_traced_script_writes_json(self, tmp_path: Path):
        """A script using @trace should produce a valid trace JSON file."""
        script = tmp_path / "traced.py"
        script.write_text(textwrap.dedent("""\
            from devtrace import trace

            @trace
            def hello():
                return 42

            hello()
        """))
        out_file = tmp_path / "out.json"
        main(["run", "-o", str(out_file), str(script)])

        assert out_file.exists()
        data = json.loads(out_file.read_text())
        assert "traceEvents" in data
        assert len(data["traceEvents"]) >= 1
        # Check the event has expected fields
        event = data["traceEvents"][0]
        assert event["ph"] == "X"
        assert "hello" in event["name"]

    def test_script_args_propagated(self, tmp_path: Path):
        """Arguments after the script should be available in sys.argv."""
        script = tmp_path / "args_check.py"
        script.write_text(textwrap.dedent("""\
            import sys
            from devtrace import trace

            @trace
            def check_args():
                assert sys.argv[1:] == ["--flag", "value"], f"Got {sys.argv}"

            check_args()
        """))
        out_file = tmp_path / "out.json"
        main(["run", "-o", str(out_file), str(script), "--flag", "value"])
        assert out_file.exists()

    def test_script_with_sys_exit(self, tmp_path: Path):
        """Scripts that call sys.exit() should be handled gracefully."""
        script = tmp_path / "exits.py"
        script.write_text(textwrap.dedent("""\
            import sys
            from devtrace import trace

            @trace
            def work():
                pass

            work()
            sys.exit(0)
        """))
        out_file = tmp_path / "out.json"
        main(["run", "-o", str(out_file), str(script)])
        assert out_file.exists()


class TestViewCommand:
    """Test ``devtrace view`` behaviour (without starting a server)."""

    def test_missing_trace_file_exits(self, tmp_path: Path):
        missing = tmp_path / "nope.json"
        with pytest.raises(SystemExit) as exc_info:
            main(["view", str(missing)])
        assert exc_info.value.code == 1

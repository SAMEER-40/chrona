"""CLI entry point: ``devtrace run <script>``."""

from __future__ import annotations

import argparse
import runpy
import sys
from pathlib import Path

from devtrace.exporter import write_trace_file
from devtrace.tracer import get_global_tracer


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="devtrace",
        description="Trace Python script execution and export a Chrome DevTools timeline.",
    )
    sub = parser.add_subparsers(dest="command")

    run_parser = sub.add_parser(
        "run",
        help="Run a Python script with tracing enabled.",
    )
    run_parser.add_argument(
        "script",
        help="Path to the Python script to execute.",
    )
    run_parser.add_argument(
        "-o", "--output",
        default="trace.json",
        help="Output path for the trace file (default: trace.json).",
    )
    return parser


def main(argv: list[str] | None = None) -> None:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        sys.exit(1)

    if args.command == "run":
        _run_script(args.script, args.output)


def _run_script(script_path: str, output_path: str) -> None:
    path = Path(script_path).resolve()
    if not path.is_file():
        print(f"devtrace: error: {script_path!r} is not a file", file=sys.stderr)
        sys.exit(1)

    # Make the script's directory importable and set sys.argv correctly
    sys.argv = [str(path)]
    script_dir = str(path.parent)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)

    tracer = get_global_tracer()

    print(f"devtrace: running {path.name} ...")
    try:
        runpy.run_path(str(path), run_name="__main__")
    except SystemExit:
        pass  # allow scripts that call sys.exit()

    events = tracer.events
    if not events:
        print("devtrace: no trace events were recorded.", file=sys.stderr)
        print("devtrace: ensure your code uses @trace decorators or the Tracer API.", file=sys.stderr)
        sys.exit(0)

    out = write_trace_file(events, output_path)
    print(f"devtrace: wrote {len(events)} events to {out}")
    print(f"devtrace: open in https://ui.perfetto.dev/ or chrome://tracing")


if __name__ == "__main__":
    main()

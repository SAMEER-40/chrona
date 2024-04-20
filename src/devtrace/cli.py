"""CLI entry point: ``devtrace run <script>`` and ``devtrace view <trace>``."""

from __future__ import annotations

import argparse
import http.server
import os
import runpy
import sys
import threading
import webbrowser
from pathlib import Path

from devtrace.exporter import write_trace_file
from devtrace.tracer import get_global_tracer


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="devtrace",
        description="Trace Python script execution and export a Chrome DevTools timeline.",
    )
    sub = parser.add_subparsers(dest="command")

    # -- run ---------------------------------------------------------------
    run_parser = sub.add_parser(
        "run",
        help="Run a Python script with tracing enabled.",
    )
    run_parser.add_argument(
        "-o", "--output",
        default="trace.json",
        help="Output path for the trace file (default: trace.json).",
    )
    run_parser.add_argument(
        "script",
        help="Path to the Python script to execute.",
    )
    run_parser.add_argument(
        "script_args",
        nargs=argparse.REMAINDER,
        help="Arguments to pass through to the script.",
    )

    # -- view --------------------------------------------------------------
    view_parser = sub.add_parser(
        "view",
        help="Open a trace file in the built-in browser viewer.",
    )
    view_parser.add_argument(
        "trace_file",
        nargs="?",
        default="trace.json",
        help="Path to a trace JSON file (default: trace.json).",
    )
    view_parser.add_argument(
        "-p", "--port",
        type=int,
        default=0,
        help="Port for the local server (default: random available port).",
    )

    return parser


def main(argv: list[str] | None = None) -> None:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        sys.exit(1)

    if args.command == "run":
        # Strip leading '--' separator from script_args if present
        script_args = args.script_args
        if script_args and script_args[0] == "--":
            script_args = script_args[1:]
        _run_script(args.script, args.output, script_args)
    elif args.command == "view":
        _view_trace(args.trace_file, args.port)


def _run_script(script_path: str, output_path: str, script_args: list[str]) -> None:
    path = Path(script_path).resolve()
    if not path.is_file():
        print(f"devtrace: error: {script_path!r} is not a file", file=sys.stderr)
        sys.exit(1)

    # Propagate arguments to the target script
    sys.argv = [str(path)] + script_args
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
        sys.exit(1)

    out = write_trace_file(events, output_path)
    print(f"devtrace: wrote {len(events)} events to {out}")
    print(f"devtrace: open with 'devtrace view' or at https://ui.perfetto.dev/")


def _view_trace(trace_file: str, port: int) -> None:
    """Serve the built-in viewer and open it in the default browser."""
    trace_path = Path(trace_file).resolve()
    if not trace_path.is_file():
        print(f"devtrace: error: {trace_file!r} not found", file=sys.stderr)
        sys.exit(1)

    viewer_dir = Path(__file__).parent / "viewer"
    if not viewer_dir.is_dir():
        print("devtrace: error: viewer assets not found", file=sys.stderr)
        sys.exit(1)

    # Copy the trace file into the viewer directory temporarily
    import shutil
    served_trace = viewer_dir / "trace.json"
    shutil.copy2(trace_path, served_trace)

    class _QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a: object, **kw: object) -> None:
            super().__init__(*a, directory=str(viewer_dir), **kw)  # type: ignore[arg-type]

        def log_message(self, format: str, *a: object) -> None:  # noqa: A002
            pass  # suppress request logs

    server = http.server.HTTPServer(("127.0.0.1", port), _QuietHandler)
    actual_port = server.server_address[1]
    url = f"http://127.0.0.1:{actual_port}/index.html"

    print(f"devtrace: serving viewer at {url}")
    print("devtrace: press Ctrl+C to stop")
    webbrowser.open(url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        if served_trace.exists():
            served_trace.unlink()


if __name__ == "__main__":
    main()

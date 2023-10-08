"""CLI entry point: ``devtrace run <script>``."""

from __future__ import annotations

import argparse
import sys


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


if __name__ == "__main__":
    main()

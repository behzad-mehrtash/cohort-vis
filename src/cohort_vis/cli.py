"""Command-line interface: CSV in, PNG/CSV out."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from .core import VALID_DIRECTIONS, VALID_VALUES, cohort_matrix

__all__ = ["main", "build_parser"]


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("events", type=Path, help="CSV file with one row per event")
    parser.add_argument("-o", "--output", type=Path, required=True, help="output file path")
    parser.add_argument("--user-col", default="user_id", help="user id column (default: user_id)")
    parser.add_argument("--time-col", default="event_time", help="timestamp column (default: event_time)")
    parser.add_argument("--freq", default="M", help="period frequency: D, W, M, Q, ... (default: M)")
    parser.add_argument(
        "--values",
        choices=VALID_VALUES,
        default="ratio",
        help="cell values: retention ratio or raw user frequency (default: ratio)",
    )
    parser.add_argument(
        "--direction",
        choices=VALID_DIRECTIONS,
        default="forward",
        help="forward: offset columns, upper-left triangle; "
        "backward: calendar columns, upper-right triangle (default: forward)",
    )
    parser.add_argument("--title", default=None, help="chart title")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cohort-vis",
        description="Cohort retention matrices and charts from a raw event log CSV.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    for name, help_text in (
        ("heatmap", "render the cohort matrix as an annotated heatmap PNG/SVG"),
        ("lines", "render one retention line per cohort as PNG/SVG"),
        ("matrix", "write the cohort matrix itself as CSV"),
    ):
        p = sub.add_parser(name, help=help_text)
        _add_common(p)
        if name != "matrix":
            p.add_argument(
                "--no-annotate", action="store_true", help="(heatmap only) skip in-cell value labels"
            )

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if not args.events.exists():
        print(f"error: events file not found: {args.events}", file=sys.stderr)
        return 2

    try:
        events = pd.read_csv(args.events)
        matrix = cohort_matrix(
            events,
            user_col=args.user_col,
            time_col=args.time_col,
            freq=args.freq,
            direction=args.direction,
            values=args.values,
        )
    except (KeyError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.command == "matrix":
        matrix.to_csv(args.output)
        print(f"wrote {matrix.shape[0]}x{matrix.shape[1]} matrix to {args.output}")
        return 0

    import matplotlib

    matplotlib.use("Agg")
    from . import plotting

    default_title = (
        f"Cohort {'retention' if args.values == 'ratio' else 'activity'} "
        f"({args.direction}-looking, {args.freq})"
    )
    title = args.title or default_title

    if args.command == "heatmap":
        ax = plotting.plot_heatmap(
            matrix,
            title=title,
            annotate=not args.no_annotate,
            value_format=args.values,
        )
    else:
        ax = plotting.plot_lines(matrix, title=title, value_format=args.values)

    ax.figure.savefig(args.output, bbox_inches="tight", facecolor=ax.figure.get_facecolor())
    print(f"wrote {args.command} to {args.output}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

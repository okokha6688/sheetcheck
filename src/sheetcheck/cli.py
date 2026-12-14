"""Command-line interface for sheetcheck."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .core import SheetCheckError, compare_tables, read_table


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sheetcheck",
        description=(
            "Reconcile two tables (CSV/TSV/XLSX) row by row and report "
            "every cell that disagrees. Exit code 0 means the tables "
            "agree, 1 means differences were found, 2 means an error."
        ),
    )
    parser.add_argument("--version", action="version", version=f"sheetcheck {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    cmp_parser = sub.add_parser(
        "compare", help="compare LEFT against RIGHT on a key column"
    )
    cmp_parser.add_argument("left", help="left table (.csv, .tsv, or .xlsx)")
    cmp_parser.add_argument("right", help="right table (.csv, .tsv, or .xlsx)")
    cmp_parser.add_argument("--key", required=True, help="key column used to match rows")
    cmp_parser.add_argument("--sheet", default=None, help="worksheet name for .xlsx files")
    cmp_parser.add_argument(
        "--tolerance",
        type=float,
        default=0.0,
        help="absolute numeric tolerance (default: 0, exact)",
    )
    cmp_parser.add_argument(
        "--rel-tolerance",
        type=float,
        default=0.0,
        help="relative numeric tolerance, e.g. 0.001 for 0.1%% (default: 0)",
    )
    cmp_parser.add_argument(
        "--ignore-case", action="store_true", help="compare text case-insensitively"
    )
    cmp_parser.add_argument(
        "--ignore-columns",
        default="",
        help="comma-separated columns to skip, e.g. updated_at,note",
    )
    cmp_parser.add_argument(
        "--columns",
        default="",
        help="comma-separated columns to compare (default: all shared columns)",
    )
    cmp_parser.add_argument(
        "--format",
        choices=["text", "json", "markdown"],
        default="text",
        help="report format (default: text)",
    )
    cmp_parser.add_argument("--out", default=None, help="write the report to this file")
    return parser


def _split(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command != "compare":  # pragma: no cover - argparse enforces this
        return 2
    try:
        left = read_table(args.left, sheet=args.sheet)
        right = read_table(args.right, sheet=args.sheet)
        report = compare_tables(
            left,
            right,
            key=args.key,
            tolerance=args.tolerance,
            rel_tolerance=args.rel_tolerance,
            ignore_case=args.ignore_case,
            ignore_columns=_split(args.ignore_columns),
            columns=_split(args.columns) or None,
        )
    except SheetCheckError as exc:
        print(f"sheetcheck: error: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        rendered = report.to_json()
    elif args.format == "markdown":
        rendered = report.to_markdown()
    else:
        status = "OK — tables agree" if report.ok else "DIFFERENCES FOUND"
        rendered = (
            f"{status}\n"
            f"key={report.key_column} left_rows={report.left_rows} "
            f"right_rows={report.right_rows} matched_rows={report.matched_rows} "
            f"mismatches={len(report.mismatches)} "
            f"missing_in_right={len(report.missing_in_right)} "
            f"extra_in_right={len(report.extra_in_right)}"
        )
        for m in report.mismatches:
            rendered += f"\n  {m.key} · {m.column}: {m.left!r} != {m.right!r}"
        for k in report.missing_in_right:
            rendered += f"\n  missing in right: {k}"
        for k in report.extra_in_right:
            rendered += f"\n  extra in right: {k}"

    if args.out:
        Path(args.out).write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0 if report.ok else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

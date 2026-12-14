"""Deterministic reconciliation of two tables (CSV / TSV / XLSX).

sheetcheck exists for one job: given two versions of the same table --
for example a workbook produced by an AI agent and the source workbook it
was derived from -- report every cell that disagrees, row by row, with the
exact key, column, and both values.  It never guesses: a cell either
matches within the stated tolerance or it is listed as a mismatch.
"""

from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence


class SheetCheckError(ValueError):
    """Raised when a table cannot be read or compared as requested."""


@dataclass
class Mismatch:
    key: str
    column: str
    left: Any
    right: Any
    difference: float | None = None


@dataclass
class Report:
    key_column: str
    left_rows: int
    right_rows: int
    matched_rows: int
    mismatches: list[Mismatch] = field(default_factory=list)
    missing_in_right: list[str] = field(default_factory=list)
    extra_in_right: list[str] = field(default_factory=list)
    columns_compared: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not (self.mismatches or self.missing_in_right or self.extra_in_right)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["ok"] = self.ok
        data["mismatch_count"] = len(self.mismatches)
        return data

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    def to_markdown(self) -> str:
        lines = [
            "# sheetcheck report",
            "",
            f"- Key column: `{self.key_column}`",
            f"- Left rows: {self.left_rows} · Right rows: {self.right_rows} · "
            f"Matched rows: {self.matched_rows}",
            f"- Columns compared: {', '.join(self.columns_compared) or '(none)'}",
            f"- Result: {'OK — no differences' if self.ok else 'DIFFERENCES FOUND'}",
            "",
        ]
        if self.missing_in_right:
            lines += ["## Rows missing in right", ""]
            lines += [f"- `{k}`" for k in self.missing_in_right] + [""]
        if self.extra_in_right:
            lines += ["## Rows extra in right", ""]
            lines += [f"- `{k}`" for k in self.extra_in_right] + [""]
        if self.mismatches:
            lines += [
                "## Cell mismatches",
                "",
                "| Key | Column | Left | Right | Difference |",
                "|---|---|---|---|---|",
            ]
            for m in self.mismatches:
                diff = "" if m.difference is None else f"{m.difference:g}"
                lines.append(
                    f"| {m.key} | {m.column} | {m.left} | {m.right} | {diff} |"
                )
            lines.append("")
        return "\n".join(lines)


def read_table(path: str | Path, sheet: str | None = None) -> list[dict[str, Any]]:
    """Read a CSV, TSV, or XLSX file into a list of row dicts.

    The first row is treated as the header.  ``sheet`` selects a worksheet
    by name for XLSX files (default: the active sheet).
    """
    p = Path(path)
    if not p.exists():
        raise SheetCheckError(f"file not found: {p}")
    suffix = p.suffix.lower()
    if suffix in {".csv", ".tsv"}:
        delimiter = "\t" if suffix == ".tsv" else ","
        with p.open(newline="", encoding="utf-8-sig") as fh:
            reader = csv.DictReader(fh, delimiter=delimiter)
            if not reader.fieldnames:
                raise SheetCheckError(f"no header row in {p}")
            return [dict(row) for row in reader]
    if suffix in {".xlsx", ".xlsm"}:
        try:
            from openpyxl import load_workbook
        except ImportError as exc:  # pragma: no cover - dependency guard
            raise SheetCheckError(
                "reading .xlsx files requires openpyxl: pip install openpyxl"
            ) from exc
        wb = load_workbook(p, read_only=True, data_only=True)
        ws = wb[sheet] if sheet else wb.active
        rows = ws.iter_rows(values_only=True)
        try:
            header = next(rows)
        except StopIteration as exc:
            raise SheetCheckError(f"empty sheet in {p}") from exc
        names = [str(h).strip() if h is not None else "" for h in header]
        if not any(names):
            raise SheetCheckError(f"no header row in {p}")
        out: list[dict[str, Any]] = []
        for raw in rows:
            if raw is None or all(v is None for v in raw):
                continue
            out.append({names[i]: raw[i] for i in range(len(names))})
        wb.close()
        return out
    raise SheetCheckError(f"unsupported file type: {p.suffix} (use .csv, .tsv, or .xlsx)")


def _to_number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        text = value.strip().replace(",", "").replace(" ", "")
        if text.endswith("%"):
            text = text[:-1]
        if not text:
            return None
        try:
            return float(text)
        except ValueError:
            return None
    return None


def _normalise_text(value: Any, ignore_case: bool) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    return text.lower() if ignore_case else text


def _cells_equal(
    left: Any,
    right: Any,
    *,
    tolerance: float,
    rel_tolerance: float,
    ignore_case: bool,
) -> tuple[bool, float | None]:
    ln, rn = _to_number(left), _to_number(right)
    if ln is not None and rn is not None:
        diff = ln - rn
        allowed = tolerance + rel_tolerance * max(abs(ln), abs(rn))
        return abs(diff) <= allowed, diff
    if (ln is None) != (rn is None):
        # One side numeric, the other not: only equal if both render empty.
        return _normalise_text(left, ignore_case) == _normalise_text(
            right, ignore_case
        ), None
    return _normalise_text(left, ignore_case) == _normalise_text(
        right, ignore_case
    ), None


def _index_by_key(
    rows: Sequence[Mapping[str, Any]], key: str, side: str
) -> dict[str, Mapping[str, Any]]:
    index: dict[str, Mapping[str, Any]] = {}
    for i, row in enumerate(rows):
        if key not in row:
            raise SheetCheckError(f"{side} table has no key column {key!r}")
        k = _normalise_text(row.get(key), ignore_case=False)
        if not k:
            raise SheetCheckError(f"{side} table row {i + 2} has an empty key")
        if k in index:
            raise SheetCheckError(f"{side} table has duplicate key {k!r}")
        index[k] = row
    return index


def compare_tables(
    left: Sequence[Mapping[str, Any]],
    right: Sequence[Mapping[str, Any]],
    *,
    key: str,
    tolerance: float = 0.0,
    rel_tolerance: float = 0.0,
    ignore_case: bool = False,
    ignore_columns: Iterable[str] = (),
    columns: Iterable[str] | None = None,
) -> Report:
    """Compare two tables row-by-row on ``key`` and return a Report."""
    if tolerance < 0 or rel_tolerance < 0:
        raise SheetCheckError("tolerances must be non-negative")
    ignored = set(ignore_columns)
    left_index = _index_by_key(left, key, "left")
    right_index = _index_by_key(right, key, "right")

    if columns is not None:
        compared = [c for c in columns if c != key and c not in ignored]
    else:
        left_cols = {c for row in left for c in row}
        right_cols = {c for row in right for c in row}
        compared = sorted((left_cols & right_cols) - {key} - ignored)

    report = Report(
        key_column=key,
        left_rows=len(left),
        right_rows=len(right),
        matched_rows=0,
        columns_compared=compared,
    )
    report.missing_in_right = sorted(set(left_index) - set(right_index))
    report.extra_in_right = sorted(set(right_index) - set(left_index))

    for k in sorted(set(left_index) & set(right_index)):
        lrow, rrow = left_index[k], right_index[k]
        row_ok = True
        for col in compared:
            equal, diff = _cells_equal(
                lrow.get(col),
                rrow.get(col),
                tolerance=tolerance,
                rel_tolerance=rel_tolerance,
                ignore_case=ignore_case,
            )
            if not equal:
                row_ok = False
                report.mismatches.append(
                    Mismatch(
                        key=k,
                        column=col,
                        left=lrow.get(col),
                        right=rrow.get(col),
                        difference=diff,
                    )
                )
        if row_ok:
            report.matched_rows += 1
    return report

"""sheetcheck — deterministic reconciliation for CSV/TSV/XLSX tables."""

from .core import Mismatch, Report, SheetCheckError, compare_tables, read_table

__all__ = [
    "Mismatch",
    "Report",
    "SheetCheckError",
    "compare_tables",
    "read_table",
]

__version__ = "0.1.1"

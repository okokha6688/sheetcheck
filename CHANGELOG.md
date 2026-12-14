# Changelog

## 0.1.1 — 2026-12-14

- README: CI and license badges, 30-second try-it example with real
  output, and a "What sheetcheck does not do" section.
- CI: update actions/checkout and actions/setup-python to current
  versions (removes Node.js 20 deprecation annotations).
- Packaging: SPDX license expression and Python version classifiers.

## 0.1.0 — 2026-12-14

- First public release.
- `sheetcheck compare` CLI for CSV, TSV, and XLSX tables.
- Row matching on a key column; duplicate or empty keys are errors.
- Numeric comparison with absolute and relative tolerances; thousands
  separators and trailing `%` handled.
- Text, JSON, and Markdown reports; exit codes 0/1/2 for CI gating.
- Library API: `read_table`, `compare_tables`, `Report`.

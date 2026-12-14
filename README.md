# sheetcheck

[![CI](https://github.com/okokha6688/sheetcheck/actions/workflows/ci.yml/badge.svg)](https://github.com/okokha6688/sheetcheck/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Deterministic reconciliation for CSV / TSV / XLSX tables. Given two
versions of the same table, sheetcheck reports **every cell that
disagrees** — key, column, both values, and the numeric difference —
and exits non-zero when anything differs, so it can gate a CI job or a
human sign-off.

## Why this exists

AI agents and scripts now produce a large share of operational
spreadsheets: monthly reports, ledgers, reconciliations, exports. Their
failures are usually silent — a transposed digit, a stale row, a total
that no longer matches its source — and a reviewer cannot re-add every
cell by eye. sheetcheck is the independent second pair of eyes: it
re-reads both files from disk, matches rows on a key column, and lists
each disagreement in a form a human can verify in seconds. It never
"fixes" numbers and never guesses; a cell either matches within the
tolerance you state or it is reported.

Typical uses:

- Verify an agent-generated workbook against the source export it was
  derived from, before a person signs off on it.
- Regression-check a monthly report pipeline: this month's output vs.
  the same inputs run through last month's logic.
- Gate a data pipeline in CI: fail the build when two systems that
  should agree stop agreeing.

## Install

```bash
pip install .
```

Requires Python 3.11+. XLSX support uses `openpyxl` (installed
automatically).

## Try it in 30 seconds

```bash
cat > source.csv <<'EOF'
id,account,amount,status
A1,Operating,1200.50,active
A3,Payroll,3820.75,pending
EOF
cat > agent_output.csv <<'EOF'
id,account,amount,status
A1,Operating,1200.50,active
A3,Payroll,3820.57,pending
EOF
sheetcheck compare source.csv agent_output.csv --key id
```

Output (exit code `1`, because a difference was found):

```text
DIFFERENCES FOUND
key=id left_rows=2 right_rows=2 matched_rows=1 mismatches=1 missing_in_right=0 extra_in_right=0
  A3 · amount: '3820.75' != '3820.57'
```

The same pair of files ships in [`examples/`](examples/) in this
repository.

## Use

```bash
sheetcheck compare source.xlsx agent_output.xlsx --key account_id
sheetcheck compare left.csv right.csv --key id --tolerance 0.01
sheetcheck compare a.xlsx b.xlsx --key id --format markdown --out report.md
sheetcheck compare a.csv b.csv --key id --ignore-columns updated_at,note
```

Exit codes: `0` tables agree · `1` differences found · `2` error
(unreadable file, missing or duplicate key, …).

Example output (the bundled [`examples/`](examples/) pair):

```text
DIFFERENCES FOUND
key=id left_rows=3 right_rows=3 matched_rows=2 mismatches=1 missing_in_right=0 extra_in_right=0
  A3 · amount: '3820.75' != '3820.57'
```

## What sheetcheck does not do

- It never edits or "fixes" your files; it only reports.
- It does not guess row matches: rows are matched on the key column
  you name, and duplicate or empty keys are an error.
- It does not upload anything: files are read locally, and the tool
  makes no network requests. Please do not attach real financial or
  personal data to issues; a minimal invented pair of files is enough
  to reproduce a problem.

Numbers are compared numerically when both sides parse as numbers
(thousands separators and a trailing `%` are handled), with an optional
absolute `--tolerance` and `--rel-tolerance`. Everything else is
compared as text (`--ignore-case` available). Rows are matched on the
key column; duplicate or empty keys are an error, never silently
merged.

## Library use

```python
from sheetcheck import compare_tables, read_table

report = compare_tables(
    read_table("source.xlsx"),
    read_table("agent_output.xlsx"),
    key="account_id",
    tolerance=0.01,
)
print(report.ok, len(report.mismatches))
print(report.to_markdown())
```

## Development

```bash
pip install -e ".[dev]"
pytest
```

## Status and maintenance

sheetcheck is maintained by its author, who uses it to verify
AI-generated operational workbooks against their sources before human
sign-off. Issues and pull requests are reviewed by the maintainer;
please include a minimal pair of files that reproduces any reported
mismatch. See [CONTRIBUTING.md](CONTRIBUTING.md) and
[SECURITY.md](SECURITY.md).

## License

MIT — see [LICENSE](LICENSE).

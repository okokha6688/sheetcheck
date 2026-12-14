# Contributing to sheetcheck

Thanks for helping make spreadsheet verification more trustworthy.

## Reporting a problem

Open an issue with:

- the sheetcheck version (`sheetcheck --version`),
- a minimal pair of input files (or the smallest excerpt) that
  reproduces the problem,
- the exact command you ran and the output you got,
- what you expected instead.

Please do not attach real financial or personal data. A two-row CSV
with invented numbers almost always reproduces a comparison bug.

## Pull requests

- Keep changes focused: one behavior change per pull request.
- Add or update tests for every behavior change; `pytest` must pass.
- Comparison semantics are the product. Any change to what counts as
  "equal" (tolerances, number parsing, key handling) needs a test that
  pins the new behavior and a note in the pull request explaining why.
- The maintainer reviews all pull requests and remains the approver of
  record; automated review comments are advisory only.

## Development setup

```bash
pip install -e ".[dev]"
pytest
```

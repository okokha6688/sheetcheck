# Security policy

sheetcheck reads local spreadsheet files and compares them. It makes
no network requests and executes no code from the files it reads
(workbooks are opened read-only with formulas evaluated to their
stored values only).

## Reporting a vulnerability

If you find a security issue — for example a crafted workbook that
crashes the parser or causes unexpected file access — please report it
privately via GitHub Security Advisories on this repository rather
than opening a public issue. The maintainer will acknowledge reports
and coordinate a fix and disclosure timeline with you.

Only the latest release is supported with security fixes.

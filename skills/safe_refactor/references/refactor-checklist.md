# Safe Refactor Checklist

Copy this template into your task notes before editing any file. Fill
in each section with command outputs and file paths — not summaries.
Any invariant you cannot check moves to **Unverified** instead of
being omitted.

## Refactor goal

- Structural change intended:
- Explicit non-goals (bug fixes or features intentionally excluded):
- Files and public entry points in scope:

## Invariants

- Return values, error types, and edge cases that must remain identical:
- External contracts (CLI flags, serialization, config keys, exports):

## Baseline evidence

- Baseline commit or ref:
- Command run on unmodified code:
- Exit code and pass count (or `before.xml` path):

## Characterization tests

- Uncovered paths identified before editing:
- Characterization tests added and verified passing on unmodified code (file and test names):

## Post-refactor verification

- Same baseline command re-run after final edit (exit code and pass count):
- Test comparison result (`compare_tests.py` or manual check confirming no disappeared or newly skipped tests):
- `verify.py` verdict and diff summary:
- Diff review confirming no behaviour changes were mixed in:

## Unverified

- Paths, callers, performance traits, or environments not checked and why:
- Rule: never claim "behaviour unchanged" for items listed here.

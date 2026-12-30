# Compare test outcomes before and after a change

Keep the test selection, environment and runner options the same. Save
reports outside the project so another run or a checkout cannot overwrite
the baseline. For example, run the first pytest command before editing
and the second after editing, from the same project root.

```sh
reports=$(mktemp -d)
python3 -m pytest -q --junitxml="$reports/before.xml"
# Make the change, then rerun the same tests.
python3 -m pytest -q --junitxml="$reports/after.xml"
python3 skills/proof_of_work/scripts/compare_tests.py "$reports/before.xml" "$reports/after.xml"
```

Adjust the script path for an installed skill. Add `--json` for structured
output. Keep both runner exit codes and the regular verify.py report.
The comparison reads saved results and cannot establish which code or
command produced them.

| Exit | Comparison result |
| --- | --- |
| 0 | At least one pass after the change, no failures, missing tests or new skips |
| 1 | A test failed or errored in the second run, including persistent failures |
| 2 | Missing cases, new skips, all skipped, or unusable reports |

A current failure takes priority over a missing case. A test that was
failing and is now skipped never counts as a recovery. Review renames,
selection changes and assertion edits before drawing conclusions. An
unchanged test name alone cannot establish equivalent coverage.

Use pytest-style JUnit XML with a `testsuite` or `testsuites` root.
Cases match on `classname` and `name`. A `failure` or `error` child
marks a failure, and `skipped` marks a skip. The tool reads individual
cases, ignoring suite totals. Reports with no cases or duplicate
identities are inconclusive. Use separate reports for different matrix
jobs and runners that repeat case names.

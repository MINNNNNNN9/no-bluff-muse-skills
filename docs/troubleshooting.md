# Troubleshooting

## "No test command detected"

The checker looks for common runners (npm, cargo, go, unittest, pytest,
Maven, Gradle, RSpec, Rake, PHPUnit, Composer, make). If your project
uses something else, or the runner lives in a subdirectory, pin it:

```toml
# .nobluff.toml
test_command = "make -C backend test"
```

Then re-run the checker and confirm the report names your command.
A green result from a command you did not expect is not evidence.

## Python discovery misses tests

For Python projects, the checker prefers pytest when it finds a pytest
configuration file, a pytest section in pyproject.toml, tox.ini or
setup.cfg, or conftest.py at the root or directly under tests/.
Without these clues a tests/ directory selects unittest discovery,
which skips free-standing pytest functions. For mixed suites without
these markers, install pytest in the active environment and pin
`test_command = "python3 -m pytest -q"` in `.nobluff.toml`.

## Test counts

If a filter leaves only one test in a suite of 20, the runner can still
exit 0. Set `--min-passed 20` or `min_passed = 20` in `.nobluff.toml`
to catch that drop. Choose a minimum that makes sense for the selected
suite or CI shard. NoBluff checks each repetition separately.

| Summary after a successful command | Default | With a minimum |
| --- | --- | --- |
| Zero passes, including all skipped | Incomplete (2) | Failed (1) |
| Some passes below the requested minimum | Pass | Failed (1) |
| Unrecognised or hidden summary | Uses command exit code | Incomplete (2) |

Other checks can still fail the run. A nonzero runner exit always fails.
The JSON report keeps the original exit code and records the count in
`tests.runs[].passed` (`null` if unknown).

The checker recognises standard terminal summaries from Python unittest,
pytest and Node.js built-in spec and TAP reporters. Keep the summary
visible (for example, use pytest -q instead of -qq). Skipped, expected
failure and pending cases do not count as passes. For unittest the
checker conservatively subtracts reported skips, including skipped
subtests. With multiple commands, only the last summary on each stream
is visible and the lower recognised count applies. For coverage of
specific tests, [compare named cases](../skills/proof_of_work/references/test-comparison.md).

## The secret scan flags a fixture

Test fixtures with fake credentials are the usual false positive.
Exclude them explicitly instead of disabling the scan:

```toml
exclude = ["fixtures/**", "*.snap"]
```

The report names the exclusions, so a reviewer can see what was skipped.
If a flagged line is a real credential, rotate it first and argue about
the scanner second.

## Claimed file "does not exist" but I created it

Check the path you claimed: `--claim` paths are relative to the project
root you passed to the checker, not to your shell's current directory.
Also check case sensitivity on Linux CI versus a case-insensitive
local filesystem — `Report.md` and `report.md` are the same file on
some machines and different files on the runner.

## Exit code 2 in CI

Read each inconclusive check. Remove `--no-run` to run tests, pin
`test_command` if detection failed, or check the scan's diagnostic.
A clean working tree alone does not cause exit code 2. Use
`--since <ref>` to inspect committed changes against the base branch.

## The skill did not trigger

Skills are picked up when a conversation starts. After installing,
start a new Muse conversation so the skill list refreshes, then ask
for the work again. If it still does not trigger, check the folder
landed in your custom-skills directory with both `SKILL.md` and
`skill.yaml` present.

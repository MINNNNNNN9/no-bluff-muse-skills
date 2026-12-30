# Verification workflows

Run the commands below from the root of a trusted project with Python
3.10+ and Git. Set `scripts` to your installed proof_of_work scripts
directory. In this repository use the following value.

```sh
scripts="$PWD/skills/proof_of_work/scripts"
python3 "$scripts/verify.py" . --repeat 3 --scope 'src/**' --scope 'tests/**'
```

## Select a version

The default checks the working directory. With `--staged` the checker
exports the index to a fresh directory. With `--since REF` it scans the
merge-base diff and tests an export of HEAD. Git errors stop verification.
Run from the repository root. Only tracked files are exported. Use an
external virtual environment or a trusted setup command for dependencies.
A checkout that needs .git, submodule contents or ignored local dependencies
may require a separate full clone. Use relative paths for file claims and
test commands. The checker inspects claims after the test run.

A temporary directory isolates file changes, not process permissions.
Only run trusted code. Test commands can use the caller's credentials,
network and filesystem.

For Python projects the checker looks for pytest markers and conventional
test functions under tests/. Install pytest when using that style. Pin
the command in .nobluff.toml if the project uses other collection rules.

## Repetition and scope

Use `--min-passed N` to catch accidental test filtering with unittest,
pytest or Node's built-in spec and TAP reporters. Each run must reach
the minimum independently. A shortfall fails and an unknown count leaves
the check incomplete. The JSON `tests.runs` array records each exit code,
pass count (null when unknown), status and reason.

Repeated runs share one checkout. Mixed zero and
nonzero exits give UNSTABLE (1). Review individual causes, including
state left by a previous run. A timeout stops the sequence. The output
tail belongs to the final run. Scope globs use the same matching rules as
scan exclusions. An unexpected path makes the result incomplete (2)
unless a check already failed (1).

## Save evidence and a handoff

```sh
reports=$(mktemp -d)
python3 "$scripts/verify.py" . --snapshot "$reports/proof.json" --handoff
python3 "$scripts/verify.py" . --check-snapshot "$reports/proof.json"
```

Use a new snapshot filename each time. Keep reports private because
command arguments and test logs may contain sensitive data. Snapshots
record UTC time, HEAD, index, worktree fingerprint, Python, platform,
checks and test output. A changed input during the run invalidates a
successful result. A later freshness check returns CURRENT (0) only
for a previously VERIFIED result with matching inputs and claimed outputs.
Otherwise it returns STALE (2) and explains what changed. Use `--json`
to read the `reasons` array. Refresh older snapshots once because they
lack output evidence.

### Check generated files

For an ignored build directory, explicitly name the deliverable when
saving the snapshot. The test command can generate it during the run.

```sh
python3 "$scripts/verify.py" . --claim-nonempty dist/report.csv --snapshot "$reports/build.json"
python3 "$scripts/verify.py" . --check-snapshot "$reports/build.json" --json
```

The verifier hashes files from `--claim`, `--claim-nonempty` and
`claim_files` after tests pass, including Git-ignored files. They must
resolve to regular files inside the project. Removing a file or changing
its bytes invalidates the evidence, even if its size stays the same.
A freshness check only reads the saved evidence and current files.
Run verification again to add claims or change the test command.

Use worktree mode and an existing commit. Ignored files, untracked
__pycache__ directories, the untracked handoff and the evidence output
are outside the fingerprint. Symlinks record the link target string.
Keep dependencies and external services consistent. A snapshot cannot
authenticate its producer or detect changes to external inputs.
The handoff replaces .nobluff/handoff.md. Review it before sharing.

## Prove a fix

```sh
python3 "$scripts/experiment.py" --suite 'python3 -m pytest -q' fix \
  --base HEAD~1 --test tests/test_cart.py \
  --reproduce 'python3 -m pytest -q tests/test_cart.py::test_total' \
  --expect 'assert 90 == 100'
```

Commit the proposed fix first. Supply the real test path and distinctive
failure text. The tool copies the selected HEAD tests onto the base,
runs the same reproduction on both exports, then runs the suite on HEAD.
Exit 0 requires a matching baseline failure (exit 1), successful new runs
and no open review questions for the supplied existing Python tests.
Pass --test once per changed test file. Use --reviewer to point to the
sibling evidence_code_review/scripts/review_tests.py if installed separately.
Inspect any additional fixtures and skipped cases before claiming a fix.

## Probe test effectiveness

```sh
python3 "$scripts/experiment.py" --suite 'python3 -m pytest -q' mutate src/cart.py --limit 10
```

A green baseline is required. Each fresh HEAD copy reverses one simple
Python comparison. The score is the fraction yielding suite exit 1.
Surviving mutants give exit 1 and no candidates give exit 2. Check for
equivalent mutations and unrelated failures before interpreting the score.
This samples comparison operators only.

## Review npm changes

```sh
python3 "$scripts/dependencies.py" --base origin/main
```

Compare package.json at the base with the working file. Inspect new,
removed and updated version ranges and changed install hooks. Review
items return 2. Root dependency mismatches in npm lock v2/v3 return 1.
This check does not resolve the transitive dependency tree. Add --audit
to query the configured npm registry, which shares dependency information.
Audit findings return 1 and unusable audit results return 2.

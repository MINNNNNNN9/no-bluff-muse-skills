# Configuring `.nobluff.toml`

Per-project defaults live in `.nobluff.toml` at the project root.
Command-line flags override the file; `--claim` adds to `claim_files`
rather than replacing it.

```toml
test_command = "python3 -m unittest discover -s tests"
claim_files = ["README.md", "docs/usage.md"]
exclude = ["fixtures/**", "*.snap"]
```

## Keys

- `test_command` — the exact command the checker runs. Pin this when
  auto-detection would pick the wrong runner, or when tests need a
  wrapper (a Makefile target, a container, a specific interpreter).
- `min_passed` — optional positive integer. For example, `min_passed = 20`
  requires at least 20 passing tests in each run. The CLI option
  `--min-passed N` takes precedence. See [supported summaries](troubleshooting.md#test-counts).
- `claim_files` — regular files every report must account for, including
  intentionally empty files. Use `--claim-nonempty report.csv` to require
  at least one byte. This also strengthens a configured claim for the
  same path. Check the format and data separately.
- `exclude` — paths skipped by the added-line scan. Intended for
  fixtures and snapshots, not for hiding real findings. The report
  lists exclusions so the skip is visible to a reviewer.

## Unknown keys are errors

A misspelled key fails loudly instead of being ignored. This is
deliberate: `test_comand = "..."` silently doing nothing would turn
your pinned test command into a check that never ran, which is exactly
the failure mode NoBluff exists to catch.

## What not to put here

No secrets, tokens, or machine-specific absolute paths. The file is
meant to be committed and shared with the team; anything personal
belongs in your shell environment, and anything secret belongs in a
secret store. If a test command needs a credential, reference an
environment variable by name and let CI provide the value.

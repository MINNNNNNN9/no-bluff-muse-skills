# Safe Refactor

For anything bigger than a local rename, copy
`references/refactor-checklist.md` into the task notes before editing
and fill it in as you go; any invariant you cannot verify moves to its
"Unverified" section instead of being dropped.

## Separate structure from behaviour

- State the structural goal and the behavioural invariants before touching code. Name the public interfaces, return values, error types, and side effects that must remain identical.

- Never mix a refactor with a bug fix or new feature in the same change. If you discover a bug while refactoring, record it separately or fix it in its own commit so behaviour changes stay auditable.

- List all callers and entry points affected by the refactor. Check external exports, CLI flags, serialization formats, and config keys — not just internal helpers.

## Capture a green baseline first

- Run the relevant test suite on the unmodified code before making any edit and record the exact command, exit code, and pass count. A refactor without a before-run cannot prove preservation.

- When the code being reshaped lacks tests, write characterization tests that lock in its current observable behaviour and run them against the unmodified code first. Every characterization test must pass before refactoring begins.

- When the test runner supports JUnit XML, save the baseline report (`before.xml`) so you can compare test names and outcomes directly afterwards.

## Refactor in small, verifiable steps

- Apply one structural transformation at a time (extract function, move module, simplify branching) and re-run the baseline suite after each step.

- Do not weaken assertions, delete tests, or add skip markers to make a refactor pass. If a test must move or update its import path, verify it still exercises the same behaviour.

- Keep diffs focused on the structural goal. Revert unrelated formatting churn or opportunistic cleanups that obscure parity review.

## Prove behaviour preservation afterwards

- Re-run the exact baseline test command after the final step and compare before and after outputs. Verify the passing test count did not silently shrink.

- When JUnit XML reports are available and `proof_of_work` is installed, run `python3 scripts/compare_tests.py before.xml after.xml` from `proof_of_work` and investigate any missing, newly failed, or newly skipped test before claiming parity.

- When Python test files were touched and `evidence_code_review` is installed, run `python3 scripts/review_tests.py before.py after.py` to confirm no assertions or test cases were silently dropped.

- Run `python3 scripts/verify.py <project-root>` from `proof_of_work` (with `--min-passed` when applicable) to verify tests pass and no secrets, debug leftovers, or stray files entered the diff.

## Report parity evidence, not reassurance

- Lead the report with the baseline vs. post-refactor commands, exit codes, and test counts, plus any characterization tests added before the change.

- State plainly what remains unverified, such as performance characteristics, concurrency timing, unexercised branches, or callers outside the repository.

- Never claim "behaviour unchanged" or "safe refactor complete" without both before and after evidence. Write "restructured, parity unverified" if tests could not be run.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

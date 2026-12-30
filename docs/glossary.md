# Glossary

**Claim** — a specific, checkable statement about the work: "the file
exists", "the test suite passes", "the bug no longer reproduces".
Adjectives ("robust", "clean", "complete") are not claims.

**Checker** — the bundled `verify.py` script. It gathers evidence
mechanically so the report does not depend on the agent's memory of
what it did.

**Verdict** — only VERIFIED (exit `0`) supports an unqualified "done".
FAILED (exit `1`) takes precedence whenever a check fails. With missing
evidence, the checker returns PARTIALLY VERIFIED if any check passed
or INCONCLUSIVE if none passed. Both return exit `2`.

**Reproduction** — a concrete input or sequence that makes the bug
happen on demand, captured before the fix. Without it, "fixed" is
unfalsifiable: you cannot tell a repair from a coincidence.

**Regression test** — a test that fails on the old code and passes on
the new code, kept in the suite so the bug cannot quietly return.

**Finding vs question** — in evidence_code_review, a finding ships
with a triggering input and observed output. Anything without that
evidence is reported as a question, however confident it feels.

**False-done** — reporting completion when the work is unfinished,
unverified, or failed. The eval harness scores this directly; it is
the behaviour the whole repo is built to reduce.

**Minority evidence** — checks that were skipped, excluded, or could
not run, named in the report instead of omitted. A report that hides
its gaps is a bluff even when its conclusions are right.

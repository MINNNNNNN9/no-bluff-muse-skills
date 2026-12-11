# Severity guide for review findings

Rank by user consequence, not by how interesting the bug is.

## Blocker

Data loss, security exposure, authentication bypass, crash on a main
path, or a change that cannot be rolled back. The verdict is always
request changes.

## Major

Wrong results in realistic conditions, broken error handling that
corrupts state, race conditions, missing validation at a trust
boundary, or new behaviour with no test coverage.

## Minor

Edge-case defects with small blast radius, performance regressions
that need unusual scale to matter, confusing naming that invites
future bugs, duplicated logic that should be shared.

## Nit

Style, formatting, and wording. Collect nits in one place, never let
them block, and never mix them into the severity ranking above them.

## Questions

Anything you suspect but could not reproduce. State the suspicion,
what you tried, and what evidence would settle it. A question is a
request for evidence, not a finding in disguise.

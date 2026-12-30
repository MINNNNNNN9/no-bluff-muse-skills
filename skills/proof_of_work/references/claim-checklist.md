# Claim checklist template

Copy this into the task notes before changing anything, then fill in
each line with evidence as you go. A line you cannot fill in is a
claim you may not make in the final report — move it to "Unverified"
instead of deleting it.

```markdown
## Claim
- Done means: <observable behaviour, not "improved X">
- Files that should exist or change: <paths>
- Command that proves it: <exact command>

## Scope
- Changed by me: <files/behaviour>
- Only read or planned, not claimed: <files/behaviour>

## Reproduction (bug fixes)
- Failure reproduced before the fix: <command + saved output>
- Same reproduction after the fix: <command + output>

## Evidence
- Tests run: <exact command>
- Test result line: <quoted output, e.g. "Ran 12 tests ... OK">
- Regression test added: <test name, or "none — why">
- verify.py verdict: <VERIFIED / FAILED / PARTIALLY VERIFIED / INCONCLUSIVE + reason>
- Diff reviewed: <files touched, anything reverted or justified>

## Unverified
- Not checked: <hardware, live service, platform, edge case>
- What would prove it: <command or check someone can run>

## Report wording
- May say "fixed/done/working" only about: <claims with evidence above>
- Must say "changed, not yet proven" about: <everything else>
```

Rules that keep the template honest:

- Fill in "Claim" before the first edit. A claim written afterwards
  tends to describe whatever happened, not what was asked for.
- Quote result lines; do not paraphrase them into "all good".
- `PARTIALLY VERIFIED` or `INCONCLUSIVE` goes in the report as-is, with the
  reason. It is not a pass with extra steps.
- An empty "Unverified" section is itself a claim. Write "none" only
  when every line above has evidence attached.

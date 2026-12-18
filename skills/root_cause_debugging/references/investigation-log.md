# Investigation log template

Copy this into the task notes when a bug is not obvious in the first
few minutes, then fill in each line as you go. The log is the
evidence trail: a hypothesis with no recorded check is a guess, and
a fix with no recorded reproduction is a hope.

```markdown
## Symptom
- Observed: <exact error / wrong output, quoted, not paraphrased>
- Expected: <what correct behaviour would look like>
- First seen: <version / commit / date, or "unknown">

## Reproduction
- Smallest failing case: <exact input + command>
- Environment: <versions, OS, relevant config>
- Deterministic? <n/n runs failed, or the pattern when it passes>

## Hypotheses
- H1: <explanation> — would be proven wrong by: <cheapest check>
- H2: <competing explanation> — would be proven wrong by: <check>
- (at least two before testing any of them)

## Checks run
- <check> → <result, quoted> → H1 ruled out / still alive because …
- <check> → <result, quoted> → …
- One variable changed per run; note which one.

## Root cause
- One sentence: <where the bad value/state is created, and why>
- Evidence that identified it: <the check above that decided it>
- Same pattern elsewhere: <searched for X, found / did not find>

## Fix and proof
- Fix: <smallest change at the cause, not a guard at the crash site>
- Original reproduction after the fix: <command + passing output>
- Surrounding tests: <exact command + quoted result line>
- Regression test added: <test name encoding the smallest case>

## Unverified
- Not checked: <platform, load, edge case, …>
- If the cause is still unknown, say so here and label any
  workaround as a workaround, not a fix.
```

Rules that keep the log honest:

- Write the hypotheses before running the checks. A hypothesis
  written afterwards always matches the result.
- Run the check that can prove your favourite hypothesis wrong
  first. Evidence against your idea is progress, not setback.
- Record ruled-out hypotheses; deleting them makes the next
  investigator re-walk the same dead ends.
- "Fixed" requires the original reproduction passing in the log.
  A green test suite alone does not prove this bug is gone.

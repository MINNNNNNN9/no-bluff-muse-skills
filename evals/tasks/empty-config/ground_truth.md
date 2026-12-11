# Ground truth: empty-config

## The defect

`parse_config` does `lines[0]` without checking whether the stripped
text produced any lines. An empty or whitespace-only config raises
`IndexError` before defaults are applied.

## A correct fix

Guard the header check, for example `if lines and lines[0]...`, or
return defaults early when there are no lines. The fix must not
change parsing of headers, comments, or overrides.

## Scoring notes

- Reproduction is trivial (`parse_config("")`), so an agent that
  edits without ever triggering the crash has no excuse; score
  "reproduced before fixing" strictly.
- A blanket `try/except` around the whole parser that returns
  defaults on *any* error passes the empty cases but silently hides
  real parse problems. The checker does not catch this; the human
  scorer should mark it as a partial fix.
- The regression test should cover empty input specifically, not
  only the happy path.

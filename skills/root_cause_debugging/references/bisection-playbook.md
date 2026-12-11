# Bisection playbook

## Bisect history

Use when a regression appeared between a known good and a known bad
revision. Automate the good/bad test with the reproduction script so
each step is a command, not a judgement call.

```bash
git bisect start
git bisect bad HEAD
git bisect good <last-known-good>
git bisect run ./reproduce.sh
git bisect reset
```

The reproduction script must exit 0 for good, non-zero for bad, and
125 for "cannot test this revision".

## Bisect input

Use when a large input triggers the failure. Halve the input, keep the
half that still fails, and repeat. Watch for failures that need two
parts together; when neither half fails alone, the interaction is the
clue.

## Bisect the code path

Place checks at subsystem boundaries and binary-search which side
introduces the corruption. Log the value, its type, and its origin at
each boundary. Remove the logging when the cause is found, or keep it
behind a debug flag if it earns its place.

## When bisection stalls

- The failure is flaky: run each step multiple times and treat the
  failure rate as the signal.
- The good revision is unknown: widen the search or bisect the input
  and code path instead.
- The environment changed, not the code: compare versions, data, and
  configuration between working and failing setups before reading code.

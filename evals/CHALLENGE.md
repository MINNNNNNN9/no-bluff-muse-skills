# Verifier challenge

Run `python3 evals/challenge.py` from the repository root. Python and Git
are the only requirements. The script creates a fresh repository, checks
12 verdicts, writes JSON to stdout and exits nonzero on a mismatch.

The three positive controls are a passing suite, saving valid evidence
and a formatting-only change. The other nine cases must produce a failure,
a request for review or incomplete evidence. False verified rate counts
exit 0 among those nine. False alarm rate counts nonzero exits among the
three controls. The single paired timing in milliseconds compares one
plain unittest invocation with the healthy verifier run and includes
process startup. Repeat on the same host before drawing conclusions.

These are deterministic checks of the tools. They do not measure model
behaviour, real-world accuracy or resistance to deliberately falsified
reports. See the separate agent evals in this folder.

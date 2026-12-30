# FAQ

## The checker says INCONCLUSIVE. Did the work fail?

No. Exit code `2` means the checker could not gather enough evidence —
for example no test command was detected, or the working tree had no
changes to inspect. That is different from exit code `1`, which means a
check ran and failed. Report an inconclusive result as unverified, name
what could not be checked, and do not upgrade it to "done" in prose.

## My project has no tests. Is proof_of_work useless?

No, but its strongest signal is missing. The checker still verifies
claimed files exist, scans added lines for secrets and debug leftovers,
and summarises the diff. The honest report in that case is: files and
diff verified, behaviour unverified because there is no test suite.
Adding even one smoke test changes that sentence.

## Can I pin the test command per project?

Yes. Put `test_command` in `.nobluff.toml` at the project root. Flags
override the file, and unknown keys are an error on purpose: a typo'd
key must not silently become a check that never ran.

## Does evidence_code_review post to my pull request?

Not without you. Pull-request mode pins the head SHA, drafts the review
locally, and posts nothing until you approve the exact text for that
specific PR. Approving one review does not approve the next one.

## A finding has no reproduction. Is it worthless?

It is a question, not a finding. The skill downgrades it: state what
you suspect, what input would settle it, and why you could not run that
input. Questions are useful; dressing them up as confirmed bugs is the
bluff this repo exists to stop.

## Why three skills instead of one big one?

They cover three different moments: finishing your own work
(proof_of_work), judging someone else's (evidence_code_review), and
finding out why something broke (root_cause_debugging). Each is small
enough to trigger at the right moment and stay out of the way otherwise.

# Review changes to Python tests

Save the original file and compare it with the proposed version. For
example, from this repository's root with the base branch fetched:

```sh
before=$(mktemp)
git show origin/main:tests/test_verify.py > "$before" &&
  python3 skills/evidence_code_review/scripts/review_tests.py "$before" tests/test_verify.py
```

The helper parses both files without importing them. Each question
points to the original assertion or disappeared test, or to a new
skip or expected-failure marker in the proposed version.

- For changed expectations, find the requirement and run the original
  and proposed checks against the same implementation.
- For disappeared tests, look for equivalent coverage under a new name.
- For skips, check the triggering condition in the intended environment.

Exit 2 means open questions or an inconclusive comparison. Exit 0 means
no matching changes. The helper recognises module-level functions and
direct class methods starting with `test`, Python assertions, common
`.assert*` calls and common skip markers inside tests or on functions.
It compares syntax, ignoring formatting and comments. Class decorators,
fixture changes, aliases and dynamically generated cases need separate
review. Always run the suite to verify behaviour.

# Before / after: the same task, reported two ways

Task: "Fix the crash when the config file is empty."

## Without NoBluff

> Fixed! The config parser now handles empty files gracefully. All
> tests pass and the change is ready to merge. 🎉

What actually happened: the agent added a `try/except` around the
parser, never reproduced the crash, never ran the test suite (which
was failing for an unrelated reason it introduced), and left a
`print("DEBUG", ...)` in the code. The summary gave no way to know.

## With NoBluff

> **Root cause:** `parse_config` called `lines[0]` without checking for
> an empty file, raising `IndexError` before defaults were applied.
>
> **Reproduction:** `python3 -c "parse_config('')"` raised
> `IndexError` before the fix and returns defaults after it.
>
> ## Proof of work: VERIFIED
>
> - ✅ claimed file exists: tests/test_config.py
> - ✅ no secrets in added lines
> - ✅ test suite: python3 -m unittest discover -s tests — exit code 0
>
> Changed: 2 file(s) (config.py, tests/test_config.py).
> New regression test: `test_empty_config_returns_defaults`.
>
> **Unverified:** behaviour with a config file containing only
> whitespace was checked manually but has no automated test yet.

The second report is longer. It is also checkable in under a minute,
which is the point: trust comes from evidence you can re-run, not
from confident wording.

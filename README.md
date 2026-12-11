# NoBluff — skills that stop Muse from bluffing

**Your agent said "done". Was it?**

AI agents are great at sounding finished. Tests that never ran, files
that were never created, bugs "fixed" without ever being reproduced —
the summary always reads the same. NoBluff replaces adjectives with
evidence.

## proof_of_work

The first skill. Before reporting completion, Muse must state the
claim, reproduce the bug before fixing it, and run the bundled
checker:

```bash
python3 skills/proof_of_work/scripts/verify.py /path/to/project --claim new_file.py
```

The checker detects and runs the test command (npm / cargo / go /
unittest / pytest / make), summarises the git diff, scans added lines
for secrets, debug leftovers, and new TODOs, and verifies claimed
files exist. Exit codes: `0` verified, `1` failed, `2` inconclusive.

## Install

Copy `skills/proof_of_work/` into your Muse custom-skills directory
(`~/workspace/custom-skills/`), then start a new conversation.

## Roadmap

- Evidence-based code review skill
- Root-cause debugging skill
- Installer, skill linter, and tests

## License

MIT

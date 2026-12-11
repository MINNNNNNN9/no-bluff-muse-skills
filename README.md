# NoBluff — skills that stop Muse from bluffing

**Your agent said "done". Was it?**

AI agents are great at sounding finished. Tests that never ran, files
that were never created, bugs "fixed" without ever being reproduced —
the summary always reads the same. NoBluff is a small set of
[Muse](https://muse.ai) skills that replace adjectives with
evidence: reproduce first, verify with a checker script, report what
remains unverified.

> 讓 Muse 不再「嘴砲式完成」：先重現、再驗證、報告附證據。

## The three skills

### proof_of_work — "done" means proven

Before reporting completion, Muse must state the claim, reproduce the
bug before fixing it, and run the bundled checker:

```bash
python3 skills/proof_of_work/scripts/verify.py /path/to/project --claim new_file.py
```

The checker detects and runs the test command (npm / cargo / go /
unittest / pytest / make), summarises the git diff, scans added lines
for secrets, debug leftovers, and new TODOs, and verifies claimed
files exist. Exit codes: `0` verified, `1` failed, `2` inconclusive —
and the skill forbids reporting "done" on anything but `VERIFIED`
without saying what could not be checked.

### evidence_code_review — findings you can reproduce

Every review finding must ship with a triggering input and observed
output, or be downgraded to a question. Findings are ranked by user
consequence, each with file/line and a fix direction, and the review
ends with an explicit verdict plus what was *not* reviewed.

### root_cause_debugging — hypotheses, not vibes

Reproduce on demand, write down competing hypotheses, run the check
most likely to prove your favourite one wrong, bisect history / input /
code path, fix the cause instead of the symptom, and guard it with a
regression test.

## Install

Copy any folder from `skills/` into your Muse custom-skills
directory (`~/workspace/custom-skills/`), then start a new
conversation. Each skill is self-contained (`SKILL.md` + `skill.yaml`,
plus scripts/references where needed).

## Roadmap

- One-command installer
- Skill format linter and test suite
- Before/after examples

## License

MIT

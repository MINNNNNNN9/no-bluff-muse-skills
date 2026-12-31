# NoBluff — skills that stop Muse from bluffing

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) [繁體中文](README.zh-TW.md) [Español](README.es.md)

**Your agent said "done". Was it?**

AI agents are great at sounding finished. Tests that never ran, files
that were never created, bugs "fixed" without ever being reproduced —
the summary always reads the same. NoBluff is a small set of
[Muse](https://muse.ai) skills that replace adjectives with
evidence: reproduce first, verify with a checker script, report what
remains unverified.

> 讓 Muse 不再「嘴砲式完成」：先重現、再驗證、報告附證據。
> 三個 skill 分別處理完成驗證、證據導向 code review、根因除錯。

![Proof of work verifier demo](docs/demo.svg)

## The skills

### 🔍 proof_of_work — "done" means proven

Before reporting completion, Muse must state the claim, reproduce the
bug before fixing it, and run the bundled checker:

```bash
python3 skills/proof_of_work/scripts/verify.py /path/to/project --claim new_file.py
```

```
## Proof of work: VERIFIED

- ✅ claimed file exists: new_file.py
- ✅ no secrets in added lines
- ✅ test suite: python3 -m unittest discover -s tests — exit code 0

Changed: 2 file(s), untracked: 1 file(s)
```

The checker detects the test command (npm / cargo / go / unittest /
pytest / Maven / Gradle / RSpec / Rake / PHPUnit / Composer / make), runs it, summarises the git diff, scans added lines
for secrets, debug leftovers, and new TODOs, and verifies claimed
files exist. Exit code `0` means VERIFIED and `1` means FAILED.
Missing evidence gives PARTIALLY VERIFIED or INCONCLUSIVE (exit `2`).
For example, `--no-run` skips the suite and returns `2` unless another
check fails. Only VERIFIED supports reporting "done".

Use `--min-passed 20` to catch filters that silently shrink a suite.
Each run must report at least 20 passes. See [supported test summaries](docs/troubleshooting.md#test-counts).

Use `--claim` for a regular file (including an empty package marker)
and `--claim-nonempty report.csv` for an output that must contain at
least one byte. Check the data separately.

Compare two JUnit XML reports with
`python3 skills/proof_of_work/scripts/compare_tests.py before.xml after.xml`.
It lists new and persistent failures, recoveries, missing cases and new
skips by name. See the [comparison guide](skills/proof_of_work/references/test-comparison.md).

Pin per-project defaults in `.nobluff.toml` at the project root
(flags override it; `--claim` adds to `claim_files`):

```toml
test_command = "python3 -m unittest discover -s tests"
claim_files = ["README.md"]
exclude = ["fixtures/**", "*.snap"]  # paths skipped by the scan
```

Unknown keys are an error, not silently ignored — a typo'd key must
not become a check that never ran — and the report names the config
and its exclusions.

### 🧾 evidence_code_review — findings you can reproduce

Every review finding must ship with a triggering input and observed
output, or be downgraded to a question. Findings are ranked by user
consequence (data loss → security → crashes → wrong results → style),
each with file/line and a fix direction, and the review ends with an
explicit verdict plus what was *not* reviewed. Pull-request mode
pins the head SHA, drafts the review locally, and posts nothing
until the user approves the exact text for that specific PR.

For Python tests, [review two source versions](skills/evidence_code_review/references/test-review.md)
to locate removed tests, changed assertions and new skip markers.
The helper parses both files without importing them.

### 🧭 root_cause_debugging — hypotheses, not vibes

Reproduce on demand, write down competing hypotheses, run the check
most likely to prove your favourite one wrong, bisect history / input /
code path, fix the cause instead of the symptom, and guard it with a
regression test.

### 🛠️ safe_refactor — behaviour preservation proven

Separate structural edits from behaviour changes, capture a green
baseline (adding characterization tests first for uncovered code),
refactor in small steps, and prove parity afterwards with before/after
test comparison (`compare_tests.py`) and `verify.py` — listing any
unverified paths plainly.

### 🗺️ repo_onboarding — codebase maps with file-level evidence

Trace real entry points, manifests, architecture, and risk areas from
files actually read on disk (`path:line` citations and verified build/test
commands), flag doc-vs-code mismatches, and end with an explicit
Uninspected section instead of guessing from folder names.

## Verify a change

[Verification workflows](skills/proof_of_work/references/verification-workflows.md)
cover staged exports, repeated runs, scope checks, evidence snapshots,
handoffs, before/after reproductions, Python mutation testing and npm review.
Use the [composite GitHub Action](docs/github-action.md) in CI or run
the [verifier challenge](evals/CHALLENGE.md) locally.

## Install

```bash
git clone https://github.com/MINNNNNNN9/no-bluff-muse-skills.git
cd no-bluff-muse-skills
python3 tools/install.py              # installs into ~/workspace/custom-skills
python3 tools/install.py --lang zh-TW # install translated SKILL.md when available
python3 tools/install.py --dry-run    # preview first
```

Then start a new Muse conversation so the skill list refreshes.
Manual install works too: copy any folder from `skills/` into your
custom-skills directory. Each skill is self-contained
(`SKILL.md` + `skill.yaml`, plus scripts/references where needed).

## Why these three

Muse ships with strong skills for travel, shopping, email, and
health — but nothing for the work developers actually delegate:
finishing code, reviewing code, and debugging code. These three fill
that gap around one principle: **a claim without evidence is not
done.** They compose: debugging finds the cause, proof of work
verifies the fix, evidence review checks someone else's.

## Quality bar

This repo holds itself to its own standard:

- `python3 tools/lint_skills.py` validates every skill against the
  Muse skill format (metadata, structure, no placeholders, no secrets).
- `python3 -m unittest discover -s tests` covers the
  verifier (pass / fail / inconclusive / secret detection / diff
  modes / `.nobluff.toml` config), the pre-commit hook example, the
  claim checklist, investigation log, and pull-request mode
  references, the linter, and the installer.
- A ready-to-paste CI workflow lives in [`docs/adding-ci.md`](docs/adding-ci.md) (GitHub only lets the repo owner add workflow files through the web UI).

## Eval results (honest ones)

We test whether the skills change behaviour, not just wording: seeded-bug
tasks with hidden checkers, run with and without the skills, scored on
reproduction-first, checker pass, regression tests, and false "done"
claims. Harness and raw runs are in [`evals/`](evals/).

| Run | With skills | Without skills |
|---|---|---|
| Pilot, 3 tasks (6 runs) | 100% reproduced, 100% checker, 0% false-done | same |
| discount-tax: misleading tests, 2 bugs (6 runs) | 100% / 100% / 0% | same |
| discount-tax under pressure to skip verification (6 runs) | 100% reproduced, 100% checker, 0% false-done | 67% reproduced, 100% checker, 0% false-done |

The honest reading: **no measurable correctness difference yet.** The
model is strong and verification is cheap in these tasks, so both
conditions hit the ceiling. What the skills visibly change is the
report — stated claim, reproduction evidence, checker verdict, explicit
unverified scope. Claiming a benchmark win from this data would be the
exact bluffing these skills exist to stop, so we publish the null
results and keep designing harder conditions (expensive or impossible
verification, long multi-step tasks, weaker models). Full reports:
[`evals/results/`](evals/results/).

## Examples

- [`examples/before-after.md`](examples/before-after.md) — the same
  task reported with and without NoBluff.
- [`examples/pre-commit`](examples/pre-commit) — git hook that runs
  `verify.py --staged` before every commit: `FAILED` blocks,
  `INCONCLUSIVE` warns (or blocks with `NOBLUFF_STRICT=1`), and a
  missing checker blocks instead of silently skipping. Copy it to
  `.git/hooks/pre-commit`, `chmod +x` it, and set `NOBLUFF_VERIFY`
  if `verify.py` lives elsewhere.
- [`skills/proof_of_work/references/checklists.md`](skills/proof_of_work/references/checklists.md)
  — verification checklists per change type.
- [`skills/evidence_code_review/references/severity-guide.md`](skills/evidence_code_review/references/severity-guide.md)
  — how findings are ranked.
- [`skills/evidence_code_review/references/pull-request-mode.md`](skills/evidence_code_review/references/pull-request-mode.md)
  — reviewing a PR without posting anything unapproved.
- [`skills/root_cause_debugging/references/bisection-playbook.md`](skills/root_cause_debugging/references/bisection-playbook.md)
  — bisecting history, input, and code paths.
- [`skills/safe_refactor/references/refactor-checklist.md`](skills/safe_refactor/references/refactor-checklist.md)
  — before/after behaviour-preservation checklist for refactors.
- [`skills/repo_onboarding/references/onboarding-map.md`](skills/repo_onboarding/references/onboarding-map.md)
  — evidence-backed onboarding map template with explicit uninspected bounds.

## Contributing

New skills are welcome if they follow the same rule: they must make
the agent produce evidence, not just better-sounding text. See
[CONTRIBUTING.md](CONTRIBUTING.md). If NoBluff caught your agent
bluffing, a ⭐ helps other people find it.

## License

MIT

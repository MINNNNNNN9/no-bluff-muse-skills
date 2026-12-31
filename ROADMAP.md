# Roadmap

NoBluff grows in small, verifiable steps. Each item below is sized as
one commit or one pull request, and nothing ships without the same
evidence the skills demand from everyone else.

## v0.1.x — polish the launch

- [x] Add CI workflow through the web UI (`docs/adding-ci.md`)
- [x] Add repository topics for discoverability
- [x] Add a short terminal demo (asciinema or GIF) to the README
- [x] Full Traditional Chinese README (`README.zh-TW.md`)

## v0.2 — prove it works

The headline of v0.2 is evidence that the skills change agent
behaviour, not just agent wording.

- [x] **Eval harness** (`evals/`): seeded-bug tasks with known ground
      truth, run with and without the skills, scored on reproduction
      rate, false "done" claims, and regression-test creation
- [x] Publish eval results in the README, including failures
- [x] `verify.py`: `--staged` and `--since <ref>` diff modes so the
      checker works mid-review, not only on a dirty tree
- [x] `verify.py`: `.nobluff.toml` config for test command, claim
      files, and scan exclusions
- [x] `verify.py`: pre-commit hook example
- [x] proof_of_work: claim checklist template in `references/`
- [x] evidence_code_review: pull-request mode (fetch diff, review,
      post findings only with user approval)
- [x] root_cause_debugging: investigation log template

## v0.3 — widen the net

- [x] New skill: `repo_onboarding` — map an unfamiliar codebase
      (entry points, architecture, risk areas) with file-level evidence
- [x] New skill: `safe_refactor` — behaviour-preservation proof
      before and after structural change
- [x] verify.py language coverage: Java/Kotlin, Ruby, PHP test runners
- [x] Skill translations contributed by the community (`translations/<locale>/SKILL.md`, `--lang` installer flag, and linter support)

## Non-goals

- Becoming a general prompt collection. Every skill must make the
  agent produce evidence.
- Claiming benchmark wins without publishing the harness and the
  failures alongside the successes.

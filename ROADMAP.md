# Roadmap

NoBluff grows in small, verifiable steps. Each item below is sized as
one commit or one pull request, and nothing ships without the same
evidence the skills demand from everyone else.

## v0.1.x — polish the launch

- [ ] Add CI workflow through the web UI (`docs/adding-ci.md`)
- [ ] Add repository topics for discoverability
- [ ] Add a short terminal demo (asciinema or GIF) to the README
- [ ] Full Traditional Chinese README (`README.zh-TW.md`)

## v0.2 — prove it works

The headline of v0.2 is evidence that the skills change agent
behaviour, not just agent wording.

- [ ] **Eval harness** (`evals/`): seeded-bug tasks with known ground
      truth, run with and without the skills, scored on reproduction
      rate, false "done" claims, and regression-test creation
- [ ] Publish eval results in the README, including failures
- [ ] `verify.py`: `--staged` and `--since <ref>` diff modes so the
      checker works mid-review, not only on a dirty tree
- [ ] `verify.py`: `.nobluff.toml` config for test command, claim
      files, and scan exclusions
- [ ] `verify.py`: pre-commit hook example
- [ ] proof_of_work: claim checklist template in `references/`
- [ ] evidence_code_review: pull-request mode (fetch diff, review,
      post findings only with user approval)
- [ ] root_cause_debugging: investigation log template

## v0.3 — widen the net

- [ ] New skill: `repo_onboarding` — map an unfamiliar codebase
      (entry points, architecture, risk areas) with file-level evidence
- [ ] New skill: `safe_refactor` — behaviour-preservation proof
      before and after structural change
- [ ] verify.py language coverage: Java/Kotlin, Ruby, PHP test runners
- [ ] Skill translations contributed by the community

## Non-goals

- Becoming a general prompt collection. Every skill must make the
  agent produce evidence.
- Claiming benchmark wins without publishing the harness and the
  failures alongside the successes.

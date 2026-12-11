# Verification checklists by change type

Use the list that matches the change. Every box needs evidence
(command output, test name, or diff reference), not a tick from memory.

## Bug fix

- [ ] Original failure reproduced before the fix, output saved
- [ ] Same reproduction passes after the fix
- [ ] Regression test added and named in the report
- [ ] Related tests still pass
- [ ] Root cause stated in one sentence

## New feature

- [ ] Happy path demonstrated end to end, not only unit tested
- [ ] Empty, boundary, and invalid inputs handled and checked
- [ ] Failure path of every new external call exercised or reasoned about
- [ ] Documentation or help text updated where users will look
- [ ] Feature can be disabled or reverted cleanly if it misbehaves

## Refactor

- [ ] Behaviour-preservation evidence: same tests pass before and after
- [ ] Public API and file formats unchanged, or changes listed explicitly
- [ ] Diff contains no unrelated behaviour edits
- [ ] Performance-sensitive paths measured if the refactor touches them

## Dependency or configuration change

- [ ] Lockfile updated and consistent with the manifest
- [ ] Clean install from scratch succeeds
- [ ] Changelog or release notes of the new version checked for breaking changes
- [ ] Rollback path is one command or one revert

## Documentation only

- [ ] Every command in the document was run as written
- [ ] Every link resolves
- [ ] Examples produce the output shown next to them
- [ ] No claim in the text exceeds what the code actually does

# Use NoBluff in a pull request

This Linux example needs Git, Python 3.10+ and the project's dependencies.
Replace the placeholder with a reviewed commit SHA containing action.yml.
Use a disposable runner with read-only permissions. The project controls
its own tests. Do not use pull_request_target or expose secrets.

```yaml
name: NoBluff
on: pull_request
permissions:
  contents: read
jobs:
  verify:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
          persist-credentials: false
          ref: ${{ github.event.pull_request.head.sha }}
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - uses: MINNNNNNN9/no-bluff-muse-skills@REVIEWED_COMMIT_SHA
        with:
          strict: 'true'
          test-integrity: 'true'
          test-command: python3 -m unittest discover -s tests
```

The base defaults to the PR base SHA. Supply base explicitly for other
events when reviewing changes. With a base, the suite runs in a temporary
HEAD export without ignored dependencies. Install Python dependencies in
the active interpreter. The integrity check compares changed Python test
files with their merge-base versions. Renames may need review.

Set `min-passed: '20'` under `with` to require 20 passing tests. A count
below the minimum fails even in advisory mode. Use strict mode to block
[missing or unrecognised counts](troubleshooting.md#test-counts) too.

To also compare two existing JUnit reports, supply the following inputs.
Generate both with the same test selection in earlier steps and keep
them in the workspace. The action does not generate those files.

```yaml
          regression-check: 'true'
          before: reports/base.xml
          after: reports/head.xml
```

Strict mode blocks exit 2. Use strict false only for advisory checks.
A failed suite or regression blocks in both modes. Inspect the logs for
individual findings. Pinning the action does not make PR code trusted.

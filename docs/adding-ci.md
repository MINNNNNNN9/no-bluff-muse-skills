# Adding CI

GitHub requires the `workflows` permission to create workflow files
through an app integration, so this file is added by the repository
owner through the web UI:

1. Open the repository on GitHub and go to the **Actions** tab.
2. Choose **set up a workflow yourself**.
3. Name the file `ci.yml` and paste the workflow below.
4. Commit it. The badge in the README will start reporting status.

```yaml
name: CI

on:
  push:
  pull_request:

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.10", "3.11", "3.12"]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}
      - name: Lint skills
        run: python3 tools/lint_skills.py
      - name: Run tests
        run: python3 -m unittest discover -s tests -v
      - name: Installer dry run
        run: python3 tools/install.py --dry-run
      - name: Dogfood the verifier on this repo
        run: python3 skills/proof_of_work/scripts/verify.py . --claim README.md
```

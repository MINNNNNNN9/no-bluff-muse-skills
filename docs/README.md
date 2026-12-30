# Documentation

Start with the [main README](../README.md) for what the three skills
do and how to install them. The guides here go deeper on specific
questions:

- [FAQ](faq.md) — inconclusive results, projects without tests,
  pull-request approval, findings versus questions.
- [Configuration](configuration.md) — pinning test commands, claim
  files, and scan exclusions in `.nobluff.toml`.
- [Troubleshooting](troubleshooting.md) — test-command detection,
  secret-scan false positives, claimed-file paths, CI exit codes,
  skills that do not trigger.
- [When not to use](when-not-to-use.md) — where evidence costs more
  than it earns, and the disclosure you still owe when you skip.
- [Glossary](glossary.md) — claim, verdict, reproduction, false-done,
  and the other terms the skills use precisely.
- [Adding CI](adding-ci.md) — the ready-to-paste workflow for running
  the linter and test suite on every push.

Eval design and results live in [`../evals/`](../evals/); planned work
is tracked in the [roadmap](../ROADMAP.md).

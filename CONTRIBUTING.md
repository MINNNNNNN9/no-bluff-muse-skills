# Contributing

Thanks for helping Muse bluff less.

## The bar for a new skill

- It must make the agent produce **evidence** (a command output, a
  reproduction, a diff, a measurement), not just better-sounding text.
- It must teach a reusable method, not log one conversation or one
  person's preferences.
- It must follow the Muse skill format: a folder under `skills/`
  containing `SKILL.md` (instructions only, bullet list, one title,
  an "Available connectors" section) and `skill.yaml` (name matching
  the folder, title, one-sentence description, category,
  include_in_prompt).
- Helper scripts go in `scripts/`, long conditional detail in
  `references/`. Scripts must actually run; say what you tested.
- No secrets, tokens, or personal data anywhere.

## Before you open a pull request

```bash
python3 tools/lint_skills.py
python3 -m unittest discover -s tests -v
python3 tools/install.py --dry-run
```

All three must pass. If your skill changes verifier behaviour, add a
test that fails without your change.

## Reporting a bluff

Found a case where an agent with these skills still claimed more than
it proved? Open an issue with the task, the report it gave, and what
the evidence actually showed. Those reports are the roadmap.

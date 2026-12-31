# Repo Onboarding

Copy `references/onboarding-map.md` into the task notes before
exploring an unfamiliar repository and fill it in from files you
actually read. Any subsystem you did not open belongs in the
"Uninspected" section instead of being guessed from folder names.

## Start from manifests and real entry points

- Inspect the top-level directory, build manifests (`pyproject.toml`, `package.json`, `Cargo.toml`, `go.mod`, `Makefile`), and CI workflows first to see what the repository actually builds and tests.

- Trace real execution entry points (CLI scripts, `main` functions, HTTP routers, background workers, exported package APIs) directly in source files rather than trusting README descriptions alone.

- Flag any mismatch between documentation (README, comments, architecture diagrams) and the code on disk, citing both locations.

## Attach file-level evidence to every claim

- Cite `path:line` (or exact command output) for every entry point, subsystem responsibility, data flow, and configuration source you report.

- Never summarize the behaviour of a file you did not open. If a directory or module looks relevant but was not read, list it under "Uninspected".

- Separate observed facts (verified in code or command output) from inferred intent or hypotheses, and downgrade unverified suspicions to open questions.

## Verify how the project builds and tests

- Identify the build, lint, and test commands from CI config or manifests, run the safest local verification command when the environment allows, and quote the exact command, exit code, and summary line.

- If tests or builds cannot run locally (missing toolchain, credentials, external database, or hardware), record the exact blocker rather than assuming the suite passes.

## Surface risk areas with concrete pointers

- Check recent change hot spots (`git log --stat -n 20` or file-level churn) and critical boundaries (authentication, secret handling, persistence, external network calls, concurrency, and untested modules).

- Give every risk area a concrete `path:line` pointer and explain what could break if edited carelessly. Avoid generic advice like "needs more tests" without naming the uncovered module.

## Close with explicit bounds

- End the onboarding map with an "Uninspected" section listing directories, vendored or generated files, runtime environments, and operational configs you did not read.

- A partial map with honest file-level evidence and clear bounds is more useful than a sweeping overview built on guesses.

## Available connectors

- [GitHub](/opt/hatch/connectors/github/CONNECTOR.md) for inspecting repositories, commit history, CI workflows, and pull requests during onboarding.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

# Repo Onboarding Map

Copy this template into your task notes before mapping an unfamiliar
codebase. Every claim must cite `path:line` or exact command output.
Never summarize files you did not open — move unread areas to
**Uninspected**.

## Repository snapshot

- Commit SHA / branch inspected:
- Primary language(s), runtime, and manifests read (`path`):
- CI workflows inspected (`path`):

## Entry points

- CLI / binaries / scripts (`path:line` and trigger):
- Services / HTTP routes / jobs (`path:line` and trigger):
- Public library exports (`path:line`):

## Architecture and data flow

- Core subsystems and responsibilities (each with `path:line` evidence):
- External dependencies, storage, and configuration boundaries (`path:line`):
- Doc vs. code mismatches found (doc `path:line` vs. code `path:line`):

## Build and test verification

- Command(s) run locally:
- Exit code and summary output (or exact blocker if not runnable):

## Risk areas

- High-churn or fragile modules (`path:line` and why):
- Security, state, or I/O boundaries (`path:line`):
- Missing or thin test coverage observed (`path`):

## Open questions

- Suspicions or ambiguous behaviours that still need code/runtime proof:

## Uninspected

- Directories, modules, generated/vendored files, or environments not read and why:
- Rule: never claim knowledge of areas listed here.

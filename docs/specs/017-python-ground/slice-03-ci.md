---
status: draft
---

# 017-03: CI and commit-title gate

## Acceptance Criteria

1. `.github/workflows/ci.yml` runs on pull requests and on pushes to `main`, on Python
   3.9 and 3.12. It fails if pytest or ruff fails. Its action versions and ruff pin match
   hopper `main` at `6df464c`.
2. `.github/workflows/pr-title.yml` fails a pull request whose title isn't a
   conventional commit with a scope (the same types and rules as hopper's).
3. `.github/workflows/jig-check.yml` runs `jig lint` and `jig check --pr`, with the
   checker fetched from `ramboz/jig` at a pinned commit, never from the PR head.
4. `.github/CODEOWNERS` covers the workflows, itself, `.claude/settings.json` and
   `docs/conventions.md`.
5. A push of this slice to `v1-poc` gets a green `CI` run. The run is linked in the
   slice's commit or review.

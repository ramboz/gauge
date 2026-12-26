# Conventions

> **Changes to this file need the owner's approval.** Shortened for the lean version on 2026-12-25, with the owner's approval of the
> [lean plan](https://github.com/ramboz/jig/blob/v3-lean/docs/lean/plan.md). How to work on this branch is in [AGENTS.md](../AGENTS.md).

## Product

- **Never write to what gauge reads:** projects, session logs, other tools' files, GitHub. A test that touches a source checks that it is unchanged afterwards.
- **An unknown value is never shown as zero or as healthy.** It reads `unknown` or `unattributed`, with the reason or its share. Every amount keeps its
  provenance: the report says which evidence it rests on.
- **No price table, and no converting between units** (ADR-0022).
- **Deadlines and time windows come from the registry only**, never from the text of a plan (ADR-0011, ADR-0018). This is about the parked forecasts.

## Code

- Python 3.9 or later, only the standard library (ADR-0020).
- Tests with pytest, one or more for each acceptance criterion, written first and seen to fail. Style with ruff (`ruff.toml`).
- Test data is invented and lives in `test/fixtures/`.

## Data

- No secret in a commit or a log.
- Session logs, prompts, costs and lists of projects are sensitive. None of them, and no path from someone's computer, goes into a test, a page or a commit.
- Reports never print the folder of a session.

## Decisions and commits

- An old decision file is never edited. A change of mind is a new file that says what it replaces. Only the owner accepts it.
- Commit titles are conventional, with a scope: `feat(spend): …`, `docs(specs): …`. Lower case after the colon, no full stop at the end.

The workflow of jig v3 (trailers, `jig check`, `jig teeth`) doesn't apply on this branch.

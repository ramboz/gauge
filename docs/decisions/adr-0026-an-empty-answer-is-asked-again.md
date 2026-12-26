---
status: accepted
---

# ADR-0026: `gauge report` asks GitHub a second time when the first answer is empty

Accepted by the owner on 2026-12-26.

## Context

[ADR-0025](adr-0025-report-from-hoppers-log-and-github.md) has `gauge report` ask GitHub "through `gh` with one call that only reads". The call is `gh pr list --search head:hopper/`.

For a repository that the active login can't see, or that doesn't exist, GitHub's search finds nothing, and `gh` answers `[]` with exit code 0. That is the same answer as for a repository without
pull requests from hopper. So the report says "Nothing from hopper", though it couldn't look. Somebody with two logins of `gh` and a private repository would believe it. That goes against
point 4 of the same decision: what isn't known is said.

## Decision

If, and only if, the answer to the search is an empty list, gauge makes a second call that only reads: `gh pr list --state all --limit 1 --json number`, without `--search`. `gh` fails with a reason if it can't
see the repository. If the second call fails, GitHub counts as not answering, with that reason.

## Options rejected

- **Only say that an empty answer can mean two things.** One call would stay enough. But everybody whose hopper hasn't built anything yet would read a doubt that gauge can settle in a second.
- **One call without `--search`, and picking hopper's pull requests from the answer.** It gives the latest 200 of the whole repository, so older ones of hopper would be missing without a word.
- **One query of GitHub's GraphQL that asks for both.** One call, but gauge would have to write and read the query for checks, labels and pull requests by itself, which `gh pr list` does now.
- **Ask always, before the search.** A second call for every report, though only an empty answer is in doubt.
- **`git ls-remote`.** It goes by the login of git, which can be another one than that of `gh`.

## Consequences

- A report with nothing from hopper takes about a second longer.
- An empty report means that gauge has looked.

## Replaces

Only "one call" in point 2 of [ADR-0025](adr-0025-report-from-hoppers-log-and-github.md), because the answer to that call can't tell an empty repository from an unseen one.
All else in ADR-0025 stays in force, so its status stays `accepted`.

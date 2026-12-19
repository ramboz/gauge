---
status: Accepted
---

# ADR-0021: The host is the UI: a CLI plus one skill per host

## Status

Accepted (2026-12-17) by the owner, who approved the gauge v1 plan to the coordinating session ("Approve all"). Proposed the same day. The owner chose this on 2026-12-17. Supersedes the UI parts of
[ADR-0001](adr-0001-runtime-zero-deps.md) (one `public/index.html`) and the dashboard
surface of [ADR-0017](adr-0017-reframe-onto-manager-lens.md).

## Context

The owner wants gauge to "run scripted with minimal UI" and to "delegate the UI to the
actual host so we don't have to run/build HTML anymore".

Specs 011, 015 and 016 and a servo design-eval gate went into an HTML card. All three
hosts render markdown in chat:

- Claude Code
- GitHub Copilot CLI
- Codex

## Options considered

### Option A: a CLI printing JSON or markdown, plus a `gauge` skill per host (chosen)

The skill runs the CLI and shows its markdown tables unchanged. It works the same on all
three hosts, with no long-running process and nothing to build.

### Option B: a Claude Code statusline item

Deferred. It works on Claude Code only, has a tight time budget, and needs a cache. The
owner wants it later, as an add-on.

### Option C: keep the local HTML page or server

Rejected by the owner.

## Decision

We will ship `gauge` as a CLI:

- `--json` is the machine contract.
- `--md` gives markdown tables for people.
- Each host gets one skill that runs the CLI and presents the markdown.

No server and no HTML. A Claude Code statusline item is recorded as later work.

## Consequences

- `src/server.mjs`, `public/index.html`, the card specs' code and `.servo/design-eval/`
  are deleted.
- Other tools (hopper, servo, a future statusline) read `--json`.
- Layout control is limited to markdown tables. This is accepted.

## Assumptions

- Each host can run a local command from a skill and render the markdown it prints.

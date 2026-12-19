---
status: Accepted
---

# ADR-0023: Use jig v3 as a plugin, retire the v2 scaffold, ship like hopper

## Status

Accepted (2026-12-17) by the owner, who approved the gauge v1 plan to the coordinating session ("Approve all"). Proposed the same day. The owner chose this on 2026-12-17.

## Context

gauge was scaffolded with jig 2.5.0, and its v2 machinery is still in the repo:

- `scaffold.json`, `oracle.sh` and `.servo/design-eval/`;
- the v2 lifecycle in `docs/workflow.md` and `docs/memory/`;
- the hot-cache `CLAUDE.md`.

jig v3's `jig lint` finds 12 problems in the old specs (v2 statuses `deferred` and
`abandoned`, and a slice with no ACs). The owner wants the pegboard tools consistent:

- the same CI and release mechanism;
- three hosts from the first release;
- "some" copied machinery is fine, but never v2's copy-everything.

## Options considered

### Option A: jig v3 as an installed plugin, with hopper's CI, release and packaging copied (chosen)

- jig: follow hopper `fb21d40`:
  - `.claude/settings.json` pins the `jig-v3` marketplace and enables it;
  - `jig-check.yml` fetches the checker at a pinned commit;
  - CODEOWNERS protects the gate files.
- CI, release and packaging: copy hopper `main` at `6df464c`:
  - `scripts/` and `.github/`;
  - release-please;
  - committed host packages for Claude Code, Codex and Copilot CLI, with a drift guard;
  - one zip per host.

### Option B: keep the v2 scaffold and add v3 beside it

Rejected. Two workflows would disagree, and jig v3 lint stays red.

## Decision

- **jig v3:** we will use it as an installed plugin.
- **v2 scaffold, removed:**
  - `scaffold.json`, `oracle.sh`, `.servo/design-eval/`;
  - `docs/workflow.md` and `docs/memory/`;
  - the v2 hot cache in `CLAUDE.md`, which becomes a pointer to `AGENTS.md`.
- **Old specs:**
  - Map their statuses so `jig lint` passes, keeping their text.
  - Closed ADRs stay as they are.
- **`docs/conventions.md`:** rewritten for Python and jig v3 (owner-approved on
  2026-12-17).
- **CI, release and packaging:** copied from hopper.

## Consequences

- gauge builds and ships like its siblings. A jig upgrade bumps the pin in two places:
  `.claude/settings.json` and `jig-check.yml`.
- The v2 skills, memory layer and Hot Cache are gone from the repo. They stay in `main`'s
  history.
- A pinned jig commit now does two jobs in gauge: the checker in CI and cost.py at run
  time (ADR-0022). They may be bumped separately.

## Assumptions

- hopper's scripts at `6df464c` work for a package named `gauge` once the names are
  changed.

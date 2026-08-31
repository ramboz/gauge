---
status: DRAFT
skill: spec-workflow
use_cases: []
---

<!-- jig self-defining vocabulary (soft, forward-only): expand each acronym on first use and link the term to docs/memory/glossary.md (or jig's lexicon). See docs/workflow.md "Self-defining vocabulary". -->

# Spec 016: Portfolio-table view

> Reserved on 2026-08-31 via `workflow.py new`. This spec is also the target
> work item of the **composed autonomous UI pilot** (jig × vellum × servo) —
> run record: jig `docs/research/R-001-composed-pilot-run.md`. The spec stands
> on its own product value; the pilot rides it, not the other way around.

## Overview

The frozen design reference for the manager dashboard
([`manager-dashboard-mockup.html`](../012-portfolio-manager-analytics/design/manager-dashboard-mockup.html))
ships **two** views of the same data: the "▦ Cards view" (built — spec 015
rebuilt the cards to it) and a "▤ **Table view** (same data,
comparison-first)" — with the explicit note "Both views shown stacked (a real
build toggles between them)". The real build has **no table view and no
toggle** today (probed 2026-08-31: the only `table` hits in
`public/index.html` are comments).

The table is the **comparison** surface the manager lens is missing: cards
give per-project depth; ranking projects against each other (progress vs.
velocity vs. spend vs. agent share) means reading several cards and holding
the numbers in your head. One slice delivers the mockup's table plus the
cards⇄table toggle, re-projecting exactly the data the cards already derive —
no new derivation, no server change.

Per the design-fidelity authoring rule (jig spec 104 / ADR-0049), the
mockup's concrete design values are extracted into checkable acceptance
criteria and the slice's fidelity gates `DONE` via a servo `design-eval`
screen (`design_review: true`), as spec 015 did for the cards.

## Assumptions

- **A1 — every table column's datum is already derived for the cards.**
  Status band + phrase (callout), milestone line + fallback, progress %,
  velocity, token cost (+ ~$), and agent share all render on the cards today
  (015-02/015-03; the 015-03 deviation log lists the stat tiles as token cost
  · agent-coauthored · velocity). Re-probe the exact field names at
  implementation start; if a column's source field turns out not to exist,
  that column renders the honest-unknown "—" and the gap is logged — never a
  freshly-invented derivation.
- **A2 — the installed servo design-eval supports a second screen entry.**
  `.servo/design-eval/config.json` already carries a `screens` array with
  `referenceSource.selector` capture; adding `portfolio-table` is config, not
  new capability. Verify the installed servo plugin version against servo
  origin/main's current design-eval schema before wiring (pilot Phase-3
  preflight).

## Non-goals

- **Column re-sorting / re-ranking.** The mockup notes "a real build lets the
  manager re-rank by cost, velocity, progress, or staleness" — behavior, not
  fidelity; a follow-up slice when demanded. The default order ships fixed
  (worst-first, same as the cards).
- **View persistence** (remembering the last-used view across reloads) —
  future refinement if the toggle proves sticky in use.
- **Attention queue.** Stays removed (owner decision, `public/index.html:644`);
  the table's Status column is not a re-introduction of it.
- **Derive/server changes.** `/api/data` and `src/*.mjs` are untouched;
  this is a render-only spec.

## Decomposition

Single vertical slice (Interface axis — a new projection of existing data
behind a view toggle). No spike: the mockup pins the target markup/CSS, the
data is already derived for the cards, and the design-eval wiring follows the
proven `portfolio-cards` screen shape.

- **016-01 (Interface)** — table view + cards⇄table toggle, built to the
  mockup's design values, default worst-first order, honest unknowns,
  `design_review: true` gated by a second design-eval screen.

## Slices

- [016-01 — table view + cards⇄table toggle](slice-01-table-view-and-toggle.md)

---
status: Accepted
---

# ADR-0019: Reframe gauge as the pegboard's spend and release lens

## Status

Accepted (2026-12-17) by the owner, who approved the gauge v1 plan to the coordinating session ("Approve all"). Proposed the same day. Narrows [ADR-0017](adr-0017-reframe-onto-manager-lens.md): its
"never slices" rule no longer holds for spend. Supersedes ADR-0017's dashboard surface
(see ADR-0021). Owner direction, relayed by the coordinating session on 2026-12-17:
"track granular spending per project, activity, release (shaper) and spec (jig)", and
keep forecasts in scope.

## Context

ADR-0017 framed gauge as a manager lens at milestone granularity: it never went below
the milestone, and an HTML card was the surface. The owner now runs the pegboard:

- jig v3 for specs and slices;
- shaper for release plans;
- servo v1 for unattended readiness and spend caps;
- hopper for dispatch.

They want to know where AI spend goes. That question only makes sense per spec and slice,
because a slice is the unit hopper dispatches and servo caps.

The forecast, RAG and attention rules (ADR-0012, ADR-0013, ADR-0018) still describe what
the owner wants from a portfolio view. The owner kept them in scope for v1.

## Options considered

### Option A: spend down to slices; progress and forecast at release level (chosen)

gauge reports spend by project, activity, release, spec and slice. For progress,
forecast, RAG and attention it stays at the release level. The milestone is a shaper
release plan, and a release's progress is the share of its specs' slices that are
`done`.

### Option B: keep "never slices", and report spend per release only

Rejected. Most spend can only be attributed to a release *through* a slice: a tag,
a run id, a claim branch or a trailer. Without the slice level, nothing reaches the
release.

### Option C: spend only, with forecasting parked

This was the research note's recommendation. The owner rejected it on 2026-12-17:
forecasts stay in v1.

## Decision

We will make gauge the pegboard's read-only spend and release lens.

- **Spend:** reported per project, activity, release, spec and slice, in each host's own
  unit.
- **Release state:** progress, forecast, RAG health and a cross-project attention queue,
  all at release level. Forecast, RAG and attention are rebuilt in Python under the rules
  of ADR-0012, ADR-0013 and ADR-0018:
  - deadlines and appetite windows are curated by hand, never parsed from prose;
  - unknown never reads as zero or healthy.
- **Not in scope:** slice and session status detail. That stays the engineer daily
  driver's job, as ADR-0017 says.

## Consequences

- One CLI answers both "where did the spend go" and "will this release hold".
- ADR-0007 and ADR-0008 (edge push to a central ingest) are not carried forward. gauge
  reads sources on demand and has no server to push to.
- The milestone is now always a shaper release. A project with no shaper plan shows
  spend and spec counts but no forecast; its forecast reads `unknown`.
- The people dimension stays deferred, as in ADR-0017.

## Assumptions

- jig specs link to releases through `release: <slug>` (jig spec 139), and shaper plans
  live at `docs/releases/<slug>.md`.
- A slice's `done` date can be recovered from git history (the commit that set
  `status: done`).

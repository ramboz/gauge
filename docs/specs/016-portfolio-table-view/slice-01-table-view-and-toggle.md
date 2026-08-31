---
status: DRAFT
dependencies: []
last_verified: 2026-08-31
design_review: true
servo_driven: true
---

<!-- jig self-defining vocabulary (soft, forward-only): expand each acronym on
     first use and link the term to docs/memory/glossary.md (or jig's lexicon).
     See docs/workflow.md "Self-defining vocabulary". -->

<!-- jig grounding (spec 064-02 / ADR-0020): ground factual claims about
     runnable surfaces by probe first (run it / read source) or a citation,
     else mark them as assumptions in the spec's `## Assumptions` section —
     never assert an unverified claim as fact. -->

<!-- PILOT MARKER (jig ADR-0059 OQ1 experiment): `servo_driven: true` above is
     the candidate trigger marker for jig's servo-delivered design-review
     gate. NOTHING reads it today — it is stamped so the composed-pilot run
     (jig R-001) can record whether a frontmatter marker or inference from
     `.servo/runs/*` is the better signal. Do not build machinery against it
     in this slice. -->

## Slice 016-01 — table view + cards⇄table toggle

**Goal:** The manager dashboard gains the mockup's comparison-first **table
view** of all projects plus a **cards⇄table toggle**, so ranking projects
against each other (progress / velocity / spend / agent share) is one glance
at aligned columns instead of reading N cards.

**DoR:**
- ✅ Spec 015 DONE (cards + derived fields the table re-projects all exist).
- ✅ Frozen design reference contains the table region
  (`docs/specs/012-portfolio-manager-analytics/design/manager-dashboard-mockup.html`,
  "▤ Table view" section — verified 2026-08-31).
- ✅ **vellum measured redline** of the mockup's table region recorded
  (composed-pilot Phase 2, 2026-08-31): [`design/redline-table.md`](design/redline-table.md)
  (schema-valid per vellum `validate_redline.py`) +
  [`design/redline-verification.md`](design/redline-verification.md) —
  **7 CONFIRMED · 0 CORRECTED · 1 not-determinable** (ok/bad status styling,
  scoped in AC3). No hand-read value needed replacing.
- [ ] servo design-eval second screen wired + frozen (composed-pilot Phase 3;
  see AC7's gate).

**Acceptance Criteria:**

1. **Cards⇄table toggle.** The dashboard header carries a two-state view
   control; **cards remain the default**; selecting "table" swaps the card
   grid for the table view (and back) without reload. The toggle's own look
   is *not* a fidelity target (the mockup shows no toggle design — it is
   excluded from the design-eval crop, like the page header today).
2. **Seven columns, same data, no new derivation.** Column order per the
   mockup: Status · Project · Active milestone / fallback · Progress ·
   Velocity 90d · Cost (out tok) · Agent %. Every cell renders a value the
   cards already derive: Status = RAG dot + the callout's status phrase;
   Project = name; Milestone = the 015-02 milestone line's target with its
   `committed` / `fallback` chip; Progress = the same % the card bar shows;
   Velocity / Cost (tokens + ~$) / Agent % = the 015-03 stat-tile values.
   `/api/data` and `src/*.mjs` unchanged.
3. **Design values per the mockup** *(vellum-verified 2026-08-31 — see
   [`design/redline-verification.md`](design/redline-verification.md); the
   measured redline [`design/redline-table.md`](design/redline-table.md)
   **governs where this list is silent** — typography inheritance
   (`system-ui`, line-height 1.5, header weight 700), word-space gaps,
   the dark-scheme palette, and measured absences (no hover / zebra /
   sticky header / fixed column widths))*:
   - table container: full-width, `border-collapse: collapse`, background
     `var(--card)`, `1px solid var(--border)`, `border-radius: 12px`,
     `overflow: hidden`;
   - cells: left-aligned, `padding: 9px 12px`, `font-size: 13px`, row
     separator `1px solid var(--border)`, **no** separator under the last
     row;
   - header cells: `font-size: 11px`, uppercase,
     `letter-spacing: .04em`, color `var(--muted)`;
   - numeric columns (Velocity, Cost, Agent %): right-aligned,
     `font-variant-numeric: tabular-nums`;
   - milestone chip: `padding: 1px 7px`, `border-radius: 9px`,
     `font-size: 11px`, background `var(--inset)`;
   - progress cell: `56×6px` mini-bar (track `var(--inset)`, fill
     `var(--accent)`, `border-radius: 3px`) + right-aligned %-figure
     (`34px` inline-block span, tabular-nums), no wrapping;
   - status cell: RAG dot (`9px` round) + status phrase at
     `font-size: 12px` in the band's semantic color, same custom-property
     palette as the cards. *Measured for warn + gray (the only bands the
     mockup renders); ok/bad cells extrapolate the same pattern from the
     palette tokens (`--good` / `--bad`) — extrapolation noted, not a
     measured fact (redline verification 7b).*
4. **Worst-first default order.** Rows sort by the existing `ragSortKey`
   (identical to the card grid's order) — attention worst-first, stable
   within a band.
5. **Honest unknowns.** A missing velocity / cost / agent-share datum renders
   an explicit "—" in its cell — never a fabricated `0`, never a blank gap
   (house discipline, as 015-03 AC3).
6. **Overflow discipline.** The table never forces page-level horizontal
   scroll; at narrow widths the table's own container scrolls (mirrors
   015-01's no-content-outside-the-box rule).
7. **Design-fidelity gate.** A second servo design-eval screen
   (`portfolio-table`: reference = the mockup's table region via
   `referenceSource.selector`; app captured with the table view active via a
   setup script) is frozen and its score meets the configured threshold —
   attested at `REVIEWED` (`design_review: true`), never re-derived by jig.

**DoD:**
- [ ] All ACs pass; full test suite green (no regressions).
- [ ] Implementer test coverage exercises each AC with at least one
      fixture — including: row-assembly (a project object → the seven cell
      values, incl. the unknown-state "—" path), default-order composition
      (worst-first via `ragSortKey`), and toggle state switching. Pure
      helpers, no DOM, per the file's existing testable-seam style.
- [ ] Each new test has been shown to fail when its feature is removed —
      the test is capable of failing, not vacuously green (mutate the
      feature, watch the test go red, restore).
- [ ] Design-fidelity: servo `design-eval` score meets threshold for the
      `portfolio-table` screen, attested at `REVIEWED`.
- [ ] Reviewed by `reviewer` subagent. Reviewer prompt built by
      `review.py`.
- [ ] Implementation review passed.
- [ ] Deviation log produced under this slice heading.
- [ ] Reconciliation sweep produced under this slice heading.
- [ ] Reconciliation review passed.
- [ ] `docs/refinement-todo.md` updated if any decisions were
      deferred during implementation.

### Close-out (post-DONE)

These items can only be ticked AFTER the final `RECONCILED → DONE`
transition. Slice-land's `check_dod` (slice 009-01) excludes them
from the count.

- [ ] `docs/specs/README.md` regenerated by `workflow.py status-board`.
      Notes column receives any load-bearing per-slice invariant
      (it's preserved across regen).
- [ ] Primer hygiene per spec 025-01 rule: **if this slice closes the
      spec** (all non-deferred slices DONE), check `CLAUDE.md`,
      `AGENTS.md`, and scaffold templates when present, then **compress**
      the spec's Active-specs entry — drop facts derivable from the
      spec dir + status board, migrate load-bearing per-slice
      invariants to the status board Notes column, keep at most a
      one-liner only for cross-cutting facts. If the spec is still
      in flight (other slices DRAFT / READY / IN_PROGRESS), leave
      the entry. If this slice introduces a new skill, add or
      update its row in the Skills table.

**Anti-horizontal-phasing check:** After this slice a manager flips one
toggle and reads all projects as ranked, aligned columns — progress,
velocity, spend, and agent share comparable in a single glance — where today
that comparison requires mentally collating N cards.

### Deviation log (after reconciliation)

The original spec is preserved above. Implementation notes:

_TODO: numbered sections covering deviations from the planned shape,
reviewer findings folded back in, doc updates, plan adherence._

### Reconciliation sweep

Record the drift-prone surfaces checked during reconciliation. The transition
gate only requires this subsection to exist; the reconciliation reviewer judges
whether coverage and rationales are honest.

| Artifact | Disposition | Rationale |
|----------|-------------|-----------|
| `README.md` | `no-op` | _TODO: why this slice did not affect the project front door, or summarize the update._ |
| `docs/specs/README.md` | `updated` | _TODO: regenerated by `workflow.py status-board`, or explain why deferred._ |
| `docs/product-vision.md` | `no-op` | _TODO: checked for behavior / scope drift._ |
| `docs/architecture.md` | `no-op` | _TODO: checked for module-boundary / public-contract drift._ |
| Primer surfaces: `CLAUDE.md` / `AGENTS.md` / scaffold templates | `no-op` | _TODO: primer hygiene checked; note compression or template updates if any._ |
| `docs/inbox.md` | `no-op` | _TODO: checked for items resolved by this slice._ |
| `docs/refinement-todo.md` | `no-op` | _TODO: checked for resolved items or new deferred decisions._ |
| `docs/memory/**` | `no-op` | _TODO: note memory-sync result or why nothing was worth capturing._ |
| `docs/decisions/README.md` / ADR index | `no-op` | _TODO: use `updated` when the slice touched ADRs; otherwise mark checked._ |
| Additional live prose / generated templates touched by this slice | `deferred` | _TODO: name owner or trigger when real cleanup remains; otherwise replace with `no-op`._ |

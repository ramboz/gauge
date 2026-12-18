---
status: done
release: gauge-v1
---

# 020: Will it hold: release progress, forecast, RAG and attention

> Drafted 2026-12-17 on `v1-poc` from the owner's decisions relayed that day. Only the owner marks it `ready`.

## Problem

The owner kept forecasts in v1 (2026-12-17). For each project's shaper releases, gauge
must say:

- how far along a release is;
- whether it will hold, by the tiers of ADR-0012, ADR-0013 and ADR-0018 (rebuilt in
  Python, not translated);
- which project needs a hand next.

Under [ADR-0019](../../decisions/adr-0019-pegboard-spend-and-release-lens.md), the
milestone is a shaper release, and its progress is the share of its specs' slices that
are `done`.

## In scope

- **Progress history:** reconstructed from git each run. There is no stored
  observations folder.
- **Forecast tiers:**
  - a hard deadline gives green or red;
  - an appetite window gives green or amber, with `over-appetite` read as cutline-due;
  - with no committed target, the read is neutral: `advancing` or `stalled`;
  - otherwise `unknown`.
- **RAG:** mapped from those tiers.
- **Attention queue:** deterministic and explained (ADR-0013), from fixed inputs.
- **`gauge status`** with `--json` and `--md`, including each release's spend so far,
  from 019.

## Not in scope

- Parsing appetite or handoff prose for dates. Targets are curated in the registry
  (ADR-0011).
- Slice or session detail, beyond counts.
- A people dimension.

## Rules carried over

- Unknown never reads as zero or healthy.
- Every `unknown` carries a reason: `no-release-plan`, `insufficient-history`,
  `target-unknown`, or `deadline-passed` while open.

## Slices

- [020-01: Release progress history from git](slice-01-history.md)
- [020-02: Forecast tiers and RAG](slice-02-forecast.md)
- [020-03: Attention queue](slice-03-attention.md)
- [020-04: `gauge status` output](slice-04-status.md)
- [020-05: Pace that adding scope doesn't slow down](slice-05-scope-stable-pace.md) (added 2026-12-18)

## Deviation log

- **020-02 AC 1:** `forecast()` also takes the release's shaper `status` (as a keyword),
  which the `closed` gate needs. The gates run in this order: `closed`, then
  `unknown (no-slices)` (020-01 AC 4: an empty series, or a last point with no slices),
  then `insufficient-history`. A shipped release with no history therefore reads
  `closed`, not `unknown`. Reasons are `pace`, `no-pace` (no positive pace with a
  deadline ahead), `complete`, `deadline-passed` and `cutline-due`; the tier-2 and
  tier-3 reads have no reason.
- **020-02 (follow-up in 020-03/020-04):** reads are conservative.
  - With a deadline but no computable pace, the read is `unknown (insufficient-history)`
    rather than red.
  - The history gate counts only points that had slices.
  - The projected finish rounds up to whole days.
- **020-05 AC 5:** markdown shows `, scope +N` only when the change is not zero, while
  `--json` always carries `scope_change`. When a release's history starts at 0/0,
  `scope_change` counts from that first point, so every slice shows as added.
- **020-01 (bug 003, 2026-12-18):** a release's series also starts with its state at the
  `--history-days` window start, stamped at that time. A release that existed before the
  window and never changed inside it also gets a closing point at "now" with that same
  state, so it reads idle (`stalled` / `at_risk`) rather than `unknown`. The read
  therefore depends on the window: with a 1-day window, one commit 30 hours old reads
  `at_risk (no-pace)` against a deadline; with the default 120 days it reads
  `insufficient-history`.

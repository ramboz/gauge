---
status: ready
---

# 020-05: Pace that adding scope doesn't slow down

Owner decision, 2026-12-18 ("pace: yes"). Today the pace is the change in `done / total`.
A release that gains slices therefore reads as slower, or even stalled, while work is
being finished. This is the ADR-0018 effect; on jig's real history, jig-v3 grew from 24
to 33 slices between 12-12 and 12-15.

## Acceptance Criteria

1. Pace is the number of slices finished per day: the change in `done` over the last 14
   days of the series, falling back to the whole series as today. Changes in `total` do
   not enter it. A slice reopened from `done` lowers `done`, so it counts against the
   pace.
2. **Tier 1:**
   - `remaining = total - done` at the last point;
   - the projected finish is `today + ceil(remaining / pace)` days;
   - a release with `pace <= 0` and slices remaining is `at_risk (no-pace)`;
   - one with nothing remaining is `on_track (complete)`.
3. **Tier 3:** `advancing` when `done` rose over the last 14 days, else `stalled`.
   Adding slices alone never reads as `stalled`.
4. A table test includes a release whose `total` grows while `done` rises. It reads
   `advancing`, and `on_track` against a deadline its slice rate meets, where the old
   ratio pace read `stalled` / `at_risk`. A second case with a reopened slice and no new
   `done` reads `stalled`.
5. `gauge status` shows the scope change over the last 14 days next to progress, for
   example `37/45 (82%), scope +9`, so growth is visible without slowing the forecast.
   In `--json` it is `progress.scope_change` (an integer, or `null` without history).
6. Every other 020-02 rule holds: the gates, tier 2, RAG, the conservative reads, and
   the boundary days.

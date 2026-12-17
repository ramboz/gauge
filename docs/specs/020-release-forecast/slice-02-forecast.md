---
status: draft
---

# 020-02: Forecast tiers and RAG

## Acceptance Criteria

1. `forecast(series, deadline, appetite_window, today)` is a pure function. It runs its
   gates before the tier choice:
   - fewer than 2 points at least 1 day apart → `unknown (insufficient-history)`;
   - a release status of `shipped` or `dropped` → `closed`.
2. **Tier 1:** with a `deadline` date, a release projected to finish by the deadline at
   its pace is `on_track`, else `at_risk`.
   - Pace is the change in progress over the last 14 days of the series, falling back
     to the whole series.
   - A past deadline with the release open is `at_risk (deadline-passed)`.
3. **Tier 2:** with no deadline but an `appetiteWindow` date, `today` on or before it is
   `within-appetite`, and after it is `over-appetite` (cutline due). The read is never
   `at_risk`.
4. **Tier 3:** with neither target, a pace above 0 over the last 14 days is `advancing`,
   else `stalled`. The read is neutral, with no colour.
5. A target value of `unknown`, or no target with tier 3 not computable, gives
   `unknown (target-unknown)`.
6. **RAG:**

   | Forecast | RAG |
   |---|---|
   | `on_track` | green |
   | `within-appetite` | green |
   | `at_risk` | red |
   | `over-appetite` | amber |
   | `advancing` | gray |
   | `stalled` | gray |
   | `unknown` | gray |
   | `closed` | none |

7. A table-driven test covers every tier, every gate, and the boundary days (on the
   deadline, and on the appetite date).

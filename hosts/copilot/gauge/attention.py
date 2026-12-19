"""Cross-project attention queue (spec 020-03, ADR-0013): computed and printed only.

Each open release gets a tier from fixed signals and the reasons that placed it there.
Order: tier, then project id, then release slug. Nothing is written anywhere.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

CLAIM_DAYS = 7


def _day(at: str):
    try:
        return datetime.fromisoformat(at[:-1] + "+00:00" if at.endswith("Z") else at).date()
    except (TypeError, ValueError, AttributeError):
        return None


def reasons(ctx: dict, today: date) -> list:
    """[(tier, source, phrase)] for one release context:
    {"forecast": {...}, "slices": [ids], "runs": [{"goal", "end"}],
     "reviews": {slice: "pass"|"fail"}, "dangling": bool,
     "passes": [{"slice", "outcome", "at"}]}"""
    out = []
    fc = ctx.get("forecast") or {}
    slices = set(ctx.get("slices") or [])
    if fc.get("forecast") == "at_risk":
        out.append((1, "forecast", f"at risk ({fc.get('reason')})"))
    if fc.get("forecast") == "over-appetite":
        out.append((2, "forecast", "over appetite: cutline due"))
    for run in ctx.get("runs") or []:
        if run.get("goal") in slices and run.get("end") in ("plateau", "cap"):
            out.append((2, "servo", f"run on {run['goal']} ended in {run['end']}"))
    for sid, verdict in sorted((ctx.get("reviews") or {}).items()):
        if sid in slices and verdict == "fail":
            out.append((3, "jig", f"newest review of {sid} failed"))
    if ctx.get("dangling"):
        out.append((3, "shaper", "specs link to this release, but it has no plan file"))
    since = today - timedelta(days=CLAIM_DAYS - 1)  # the last 7 days, today included
    clashes = sorted({p.get("slice") for p in ctx.get("passes") or []
                      if p.get("outcome") == "claimed-elsewhere" and p.get("slice") in slices
                      and (_day(p.get("at")) or date.min) >= since})
    if clashes:
        out.append((3, "hopper", f"claimed elsewhere in the last {CLAIM_DAYS} days: "
                                 f"{', '.join(clashes)}"))
    return out


def queue(entries: list, today: date) -> list:
    """entries: [{"project", "release", **ctx}] for open releases.
    Returns [{"project", "release", "tier", "reasons": [{"source", "reason"}]}], ordered."""
    out = []
    for e in entries:
        found = reasons(e, today)
        tier = min((t for t, _, _ in found), default=4)
        listed = [{"source": s, "reason": r} for t, s, r in sorted(found)] or \
            [{"source": None, "reason": "no signal"}]
        out.append({"project": e["project"], "release": e["release"], "tier": tier,
                    "reasons": listed})
    out.sort(key=lambda x: (x["tier"], x["project"], x["release"]))
    return out

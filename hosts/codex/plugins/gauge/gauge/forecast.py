"""Release forecast tiers and RAG (spec 020-02): one pure function, no clock of its own.

Gates run before the tier choice. Targets come only from the registry (ADR-0011): a
hard `deadline` (tier 1), else a soft `appetiteWindow` (tier 2), else a neutral, date-free
pace (tier 3). Unknown never reads as healthy (ADR-0012, ADR-0018).
"""

from __future__ import annotations

import math
from datetime import date, datetime, timedelta, timezone

PACE_DAYS = 14
RAG = {"on_track": "green", "within-appetite": "green", "at_risk": "red",
       "over-appetite": "amber", "advancing": "gray", "stalled": "gray", "unknown": "gray",
       "closed": None}


def _when(at: str) -> datetime:
    return datetime.fromisoformat(at[:-1] + "+00:00" if at.endswith("Z") else at)


def _progress(point: dict):
    return point["done"] / point["total"] if point["total"] else None


def _at(series: list, moment: datetime):
    """The point in effect at `moment` (the last one at or before it), or None."""
    found = None
    for p in series:
        if _when(p["at"]) <= moment:
            found = p
    return found


def _window(today: date):
    end = datetime(today.year, today.month, today.day, 23, 59, 59, tzinfo=timezone.utc)
    return end - timedelta(days=PACE_DAYS), end


def _pace(series: list, today: date):
    """Slices finished per day (020-05: changes in total don't count) over the last
    PACE_DAYS, else over the whole series from its first point with slices."""
    start, end = _window(today)
    now, then = _at(series, end), _at(series, start)
    if now is None:
        return None
    if then is not None and then["total"]:
        return (now["done"] - then["done"]) / PACE_DAYS
    first = next((p for p in series if p["total"]), None)  # skip leading 0/0 points
    if first is None:
        return None
    days = (end - _when(first["at"])).total_seconds() / 86400
    if days <= 0:
        return None
    return (now["done"] - first["done"]) / days


def scope_change(series: list, today: date):
    """Change in a release's slice count over the last PACE_DAYS (from the first point
    when the series starts inside the window), or None with no history."""
    start, end = _window(today)
    now = _at(series, end)
    if now is None:
        return None
    then = _at(series, start) or series[0]
    return now["total"] - then["total"]


def _result(tier: str, reason=None) -> dict:
    return {"forecast": tier, "reason": reason, "rag": RAG[tier]}


def _date(value):
    return date.fromisoformat(value) if value and value != "unknown" else value


def forecast(series: list, deadline, appetite_window, today: date, status=None) -> dict:
    """{"forecast", "reason", "rag"} for one release. `today` is passed in, never read."""
    if status in ("shipped", "dropped"):
        return _result("closed", status)
    if not series or not series[-1]["total"]:
        return _result("unknown", "no-slices")
    times = [_when(p["at"]) for p in series if p["total"]]  # points that had slices
    if len(times) < 2 or max(times) - min(times) < timedelta(days=1):
        return _result("unknown", "insufficient-history")
    deadline, window = _date(deadline), _date(appetite_window)
    pace = _pace(series, today)
    progress = _progress(series[-1])
    if deadline == "unknown" or (deadline is None and window == "unknown"):
        return _result("unknown", "target-unknown")
    if isinstance(deadline, date):
        if progress >= 1:
            return _result("on_track", "complete")
        if today > deadline:
            return _result("at_risk", "deadline-passed")
        if pace is None:
            return _result("unknown", "insufficient-history")
        if pace <= 0:
            return _result("at_risk", "no-pace")
        remaining = series[-1]["total"] - series[-1]["done"]
        finish = today + timedelta(days=math.ceil(remaining / pace))  # conservative
        return _result("on_track" if finish <= deadline else "at_risk", "pace")
    if isinstance(window, date):
        if today <= window:
            return _result("within-appetite", None)
        return _result("over-appetite", "cutline-due")
    if pace is None:
        return _result("unknown", "target-unknown")
    return _result("advancing" if pace > 0 else "stalled", None)

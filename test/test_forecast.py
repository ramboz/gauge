"""Slice 020-02: forecast tiers and RAG."""

from datetime import date

import pytest

from gauge.forecast import RAG, forecast


def s(*points):
    return [{"at": f"2026-12-{d:02d}T10:00:00Z", "done": done, "total": total}
            for d, done, total in points]


HALF = s((1, 0, 10), (11, 5, 10))         # 5 of 10 in 10 days: 0.05/day, pace window 14d
FLAT = s((1, 2, 10), (2, 2, 10))
DONE = s((1, 5, 10), (11, 10, 10))
TODAY = date(2026, 12, 11)

CASES = [
    # gates, before any tier
    ("closed shipped", HALF, "2027-01-01", None, TODAY, "shipped", "closed", "shipped"),
    ("closed dropped", [], None, None, TODAY, "dropped", "closed", "dropped"),
    ("no slices", s((1, 0, 0), (5, 0, 0)), "2027-01-01", None, TODAY, None, "unknown",
     "no-slices"),
    ("empty series", [], "2027-01-01", None, TODAY, None, "unknown", "no-slices"),
    ("one point", s((1, 1, 10)), "2027-01-01", None, TODAY, None, "unknown",
     "insufficient-history"),
    ("same day", [{"at": "2026-12-01T10:00:00Z", "done": 0, "total": 2},
                  {"at": "2026-12-01T18:00:00Z", "done": 1, "total": 2}],
     "2027-01-01", None, TODAY, None, "unknown", "insufficient-history"),
    # tier 1: deadline. HALF needs 10 more days at 0.05/day -> 2026-12-21
    ("on track", HALF, "2026-12-25", None, TODAY, None, "on_track", "pace"),
    ("finishes on the deadline", HALF, "2026-12-21", None, TODAY, None, "on_track", "pace"),
    ("one day short", HALF, "2026-12-20", None, TODAY, None, "at_risk", "pace"),
    ("on the deadline day, open", HALF, "2026-12-11", None, TODAY, None, "at_risk", "pace"),
    ("deadline passed", HALF, "2026-12-10", None, TODAY, None, "at_risk", "deadline-passed"),
    ("no pace", FLAT, "2027-01-01", None, date(2026, 12, 3), None, "at_risk", "no-pace"),
    ("complete", DONE, "2026-12-01", None, TODAY, None, "on_track", "complete"),
    ("deadline wins over window", HALF, "2026-12-25", "2026-12-01", TODAY, None, "on_track",
     "pace"),
    # tier 2: appetite window
    ("within appetite", HALF, None, "2026-12-12", TODAY, None, "within-appetite", None),
    ("on the appetite date", HALF, None, "2026-12-11", TODAY, None, "within-appetite", None),
    ("over appetite", HALF, None, "2026-12-10", TODAY, None, "over-appetite", "cutline-due"),
    # tier 3: neutral pace
    ("advancing", HALF, None, None, TODAY, None, "advancing", None),
    ("stalled", FLAT, None, None, date(2026, 12, 3), None, "stalled", None),
    # unknown targets
    ("deadline unknown", HALF, "unknown", None, TODAY, None, "unknown", "target-unknown"),
    ("window unknown", HALF, None, "unknown", TODAY, None, "unknown", "target-unknown"),
]


@pytest.mark.parametrize("name,series,deadline,window,today,status,tier,reason", CASES,
                         ids=[c[0] for c in CASES])
def test_tiers_and_gates(name, series, deadline, window, today, status, tier, reason):
    got = forecast(series, deadline, window, today, status=status)
    assert (got["forecast"], got["reason"]) == (tier, reason)
    assert got["rag"] == RAG[tier]


def test_rag_table():
    assert RAG == {"on_track": "green", "within-appetite": "green", "at_risk": "red",
                   "over-appetite": "amber", "advancing": "gray", "stalled": "gray",
                   "unknown": "gray", "closed": None}


def test_pace_uses_the_last_14_days_when_the_series_covers_them():
    old = s((1, 0, 10), (2, 8, 10), (20, 8, 10), (28, 9, 10))
    # progress 0.8 on the 14th, 0.9 now (28th): 0.1 / 14 days; 1 left -> 14 days -> Jan 11
    assert forecast(old, "2027-01-11", None, date(2026, 12, 28))["forecast"] == "on_track"
    assert forecast(old, "2027-01-09", None, date(2026, 12, 28))["forecast"] == "at_risk"


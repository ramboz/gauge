"""Slice 020-03: attention queue."""

from datetime import date

from gauge.attention import queue

TODAY = date(2026, 12, 18)


def entry(project, release, forecast=None, **ctx):
    return {"project": project, "release": release, "slices": ["001-01", "001-02"],
            "forecast": {"forecast": forecast or "advancing", "reason": "pace"}, **ctx}


def tiers(q):
    return [(x["project"], x["release"], x["tier"]) for x in q]


def test_tiers_and_order():
    q = queue([
        entry("b/b", "quiet"),
        entry("a/a", "late", "at_risk"),
        entry("a/a", "over", "over-appetite"),
        entry("c/c", "capped", runs=[{"goal": "001-02", "end": "cap"}]),
        entry("a/a", "plateau", runs=[{"goal": "001-01", "end": "plateau"}]),
        entry("a/a", "reviewed", reviews={"001-01": "fail", "001-02": "pass"}),
        entry("a/a", "orphan", dangling=True),
        entry("a/a", "clash", passes=[{"slice": "001-01", "outcome": "claimed-elsewhere",
                                       "at": "2026-12-12T09:00:00Z"}]),
        entry("a/a", "quiet"),
    ], TODAY)
    assert tiers(q) == [
        ("a/a", "late", 1),
        ("a/a", "over", 2), ("a/a", "plateau", 2), ("c/c", "capped", 2),
        ("a/a", "clash", 3), ("a/a", "orphan", 3), ("a/a", "reviewed", 3),
        ("a/a", "quiet", 4), ("b/b", "quiet", 4),
    ]


def test_reasons_carry_their_source_and_no_signal_is_said():
    q = queue([entry("a/a", "x", "at_risk", runs=[{"goal": "001-01", "end": "cap"}],
                     dangling=True),
               entry("a/a", "y")], TODAY)
    assert q[0]["reasons"] == [
        {"source": "forecast", "reason": "at risk (pace)"},
        {"source": "servo", "reason": "run on 001-01 ended in cap"},
        {"source": "shaper", "reason": "specs link to this release, but it has no plan file"},
    ]
    assert q[1]["reasons"] == [{"source": None, "reason": "no signal"}]


def test_neutral_and_unknown_forecasts_stay_in_tier_4():
    q = queue([entry("a/a", r, f) for r, f in (("s", "stalled"), ("v", "advancing"),
                                               ("u", "unknown"), ("w", "within-appetite"),
                                               ("o", "on_track"))], TODAY)
    assert {x["tier"] for x in q} == {4}


def test_signals_only_count_for_the_releases_own_slices_and_recent_claims():
    q = queue([
        entry("a/a", "other-slice", runs=[{"goal": "009-01", "end": "cap"}],
              reviews={"009-01": "fail"}),
        entry("a/a", "passing-run", runs=[{"goal": "001-01", "end": "pass"}]),
        entry("a/a", "old-claim", passes=[{"slice": "001-01", "outcome": "claimed-elsewhere",
                                           "at": "2026-12-10T09:00:00Z"}]),
        entry("a/a", "launched", passes=[{"slice": "001-01", "outcome": "launched",
                                          "at": "2026-12-17T09:00:00Z"}]),
    ], TODAY)
    assert {x["tier"] for x in q} == {4}


def test_same_inputs_same_order():
    entries = [entry("b/b", "z"), entry("a/a", "y"), entry("a/a", "x", "at_risk")]
    assert queue(entries, TODAY) == queue(list(reversed(entries)), TODAY)


def test_the_claim_window_is_seven_days_including_today():
    def claim(at):
        return entry("a/a", at, passes=[{"slice": "001-01", "outcome": "claimed-elsewhere",
                                         "at": f"{at}T00:00:00Z"}])
    q = queue([claim("2026-12-12"), claim("2026-12-11")], TODAY)
    assert {x["release"]: x["tier"] for x in q} == {"2026-12-12": 3, "2026-12-11": 4}

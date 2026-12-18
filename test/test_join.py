"""Slice 019-01: join and attribution precedence."""

import json

from conftest import FIXTURES, fixture_setup

from gauge import spend

EXPECTED = json.loads((FIXTURES / "expected.json").read_text())
KEYS = ("project", "release", "spec", "slice", "item_source", "run_id")


def base(**over):
    rec = {"v": 1, "kind": "spend", "host": "claude", "session": "s", "at": "2026-12-01T00:00Z",
           "amount": 1.0, "unit": "usd", "model": None, "agent": None, "skill": None,
           "project": None, "activity": "research", "activity_source": "guess",
           "release": None, "spec": None, "slice": None, "item_source": "none",
           "run_id": None, "tags": {}, "cwd": "/w/shop", "branch": "main"}
    rec.update(over)
    return rec


def joined(tmp_path, monkeypatch, *records):
    fixture_setup(tmp_path, monkeypatch, list(records))
    return spend.collect()["records"]


def test_fixture_sessions_match_expected(tmp_path, monkeypatch):
    fixture_setup(tmp_path, monkeypatch)
    got = spend.collect()
    by_session = {}
    for r in got["records"]:
        by_session.setdefault(r["session"], []).append(r)
    for session, want in EXPECTED["sessions"].items():
        recs = by_session[session]
        for key in KEYS:
            assert {r[key] for r in recs} == {want[key]}, (session, key)
        assert round(sum(r["amount"] for r in recs), 6) == want["amount"], session
        if "activity" in want:
            assert {r["activity"] for r in recs} == {want["activity"]}, session
            assert {r["activity_source"] for r in recs} == {want["activity_source"]}, session
    assert got["not_yet_priced"] == EXPECTED["not_yet_priced"]


def test_project_from_registry_only_when_missing_or_a_bare_folder(tmp_path, monkeypatch):
    repo = fixture_setup(tmp_path, monkeypatch, [])
    recs = joined(tmp_path, monkeypatch,
                  base(session="a", project=None, cwd="/w/shop"),
                  base(session="b", project="shop", cwd="/w/shop"),
                  base(session="c", project="other/repo", cwd="/w/shop"),
                  base(session="d", project=None, cwd="/elsewhere"))
    assert str(repo)  # the stand-in rewrote /w/shop to the fixture repo
    assert [r["project"] for r in recs] == ["acme/shop", "acme/shop", "other/repo", None]


def test_run_session_takes_the_run_and_its_goal_when_evidence_is_weaker(tmp_path, monkeypatch):
    recs = joined(tmp_path, monkeypatch,
                  base(session="c-run-0001", item_source="file", slice="007-01", spec="007"),
                  base(session="c-run-0001", item_source="tag", slice="007-01", spec="007",
                       activity="review", activity_source="tag"),
                  base(session="c-run-0001", item_source="none"))
    assert [r["run_id"] for r in recs] == ["a1b2c3d4e5f6"] * 3
    assert [(r["slice"], r["item_source"]) for r in recs] == [
        ("007-02", "run"), ("007-01", "tag"), ("007-02", "run")]
    assert [(r["activity"], r["activity_source"]) for r in recs] == [
        ("implement", "run"), ("review", "tag"), ("implement", "run")]


def test_claim_branch_when_there_is_no_run(tmp_path, monkeypatch):
    recs = joined(tmp_path, monkeypatch,
                  base(session="x1", branch="hopper/007-01", item_source="trailer",
                       slice="007-02", spec="007"),
                  base(session="x2", branch="hopper/007-01", item_source="tag",
                       slice="007-02", spec="007"),
                  base(session="x3", branch="hopper/bad"))
    assert [(r["slice"], r["item_source"], r["run_id"]) for r in recs] == [
        ("007-01", "branch", None), ("007-02", "tag", None), (None, "none", None)]


def test_spec_from_slice_and_release_only_from_the_spec(tmp_path, monkeypatch):
    recs = joined(tmp_path, monkeypatch,
                  base(session="r1", slice="007-02", spec=None, item_source="file"),
                  base(session="r2", spec="007", item_source="file", release="forged"),
                  base(session="r3", slice="008-01", spec="008", item_source="file"),
                  base(session="r4", slice="099-01", spec="099", item_source="file"))
    assert [(r["spec"], r["release"]) for r in recs] == [
        ("007", "checkout-v2"), ("007", "checkout-v2"), ("008", "no-such-plan"), ("099", None)]


def test_release_follows_the_records_own_project(tmp_path, monkeypatch):
    recs = joined(tmp_path, monkeypatch,
                  base(session="o1", project="other/repo", cwd="/elsewhere", slice="007-01",
                       spec="007", item_source="tag"))
    assert recs[0]["release"] is None

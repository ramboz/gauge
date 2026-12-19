"""Slice 019-01: join and attribution precedence."""

import json

from conftest import FIXTURES, fixture_setup, write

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
    recs = joined(tmp_path, monkeypatch,
                  base(session="a", project=None, cwd="/w/shop"),
                  base(session="b", project="shop", cwd="/w/shop"),
                  base(session="c", project="other/repo", cwd="/w/shop"),
                  base(session="d", project=None, cwd="/elsewhere"))
    assert [r["project"] for r in recs] == ["acme/shop", "acme/shop", "other/repo", None]


def test_run_session_takes_the_run_and_its_goal_when_evidence_is_weaker(tmp_path, monkeypatch):
    recs = joined(tmp_path, monkeypatch,
                  base(session="c-run-0001", item_source="file", slice="007-01", spec="007"),
                  base(session="c-run-0001", item_source="tag", slice="007-01", spec="007",
                       activity="review", activity_source="tag"),
                  base(session="c-run-0001", item_source="none", activity=None,
                       activity_source="none"))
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


def ledger(tmp_path, monkeypatch, entries):
    p = write(tmp_path, "ledger2.jsonl", "".join(json.dumps(e) + "\n" for e in entries))
    monkeypatch.setenv("SERVO_LEDGER", str(p))


def records(tmp_path, *recs):
    """Replace the stand-in cost.py's output (fixture_setup already pointed at it)."""
    write(tmp_path, "records.jsonl", "".join(json.dumps(r) + "\n" for r in recs))


def test_only_a_hopper_launched_run_turns_a_guess_into_implement(tmp_path, monkeypatch):
    fixture_setup(tmp_path, monkeypatch, [])
    ledger(tmp_path, monkeypatch, [
        {"kind": "launch", "run_id": "a1b2c3d4e5f6", "goal": "007-02", "host": "claude",
         "unit": "usd", "reserved": 2},
        {"kind": "observe", "run_id": "a1b2c3d4e5f6", "session_id": "hop"},
        {"kind": "launch", "run_id": "byhand", "goal": "007-01", "host": "claude",
         "unit": "usd", "reserved": 2},
        {"kind": "observe", "run_id": "byhand", "session_id": "manual"}])
    records(tmp_path, base(session="hop"), base(session="manual"))
    got = spend.collect()["records"]
    assert [(r["run_id"], r["slice"], r["activity"], r["activity_source"]) for r in got] == [
        ("a1b2c3d4e5f6", "007-02", "implement", "run"),
        ("byhand", "007-01", "research", "guess")]


def test_a_run_without_a_slice_lets_the_claim_branch_apply(tmp_path, monkeypatch):
    fixture_setup(tmp_path, monkeypatch, [])
    ledger(tmp_path, monkeypatch, [
        {"kind": "launch", "run_id": "nogoal", "goal": "polish-docs", "host": "claude",
         "unit": "usd", "reserved": 2},
        {"kind": "observe", "run_id": "nogoal", "session_id": "s9"}])
    records(tmp_path, base(session="s9", branch="hopper/007-01", item_source="file",
                           slice="007-02", spec="007"))
    [got] = spend.collect()["records"]
    assert (got["run_id"], got["slice"], got["item_source"]) == ("nogoal", "007-01", "branch")


def test_a_pass_that_did_not_launch_gives_no_slice_and_no_implement(tmp_path, monkeypatch):
    """The fixture's claimed-elsewhere pass names run b2c3d4e5f6a1 for 007-02."""
    fixture_setup(tmp_path, monkeypatch, [])
    ledger(tmp_path, monkeypatch, [
        {"kind": "launch", "run_id": "b2c3d4e5f6a1", "goal": "not-a-slice", "host": "claude",
         "unit": "usd", "reserved": 2},
        {"kind": "observe", "run_id": "b2c3d4e5f6a1", "session_id": "ce"}])
    records(tmp_path, base(session="ce"))
    [got] = spend.collect()["records"]
    assert (got["run_id"], got["slice"], got["activity"]) == ("b2c3d4e5f6a1", None, "research")


def passes_repo(tmp_path, *rows):
    """Point the registry at a project whose passes file holds `rows`."""
    repo = tmp_path / "shop"
    write(repo, ".hopper/passes.jsonl", "".join(json.dumps(r) + "\n" for r in rows))
    write(tmp_path, "config.json", json.dumps(
        {"version": 1, "projects": [{"id": "acme/shop", "path": str(repo)}]}))


STARTED = {"slice": "007-02", "outcome": "started", "run_id": "r1", "exit": None}
LAUNCHED = dict(STARTED, outcome="launched", exit=0, publish="draft-opened", pr="u")


def test_a_started_pass_joins_its_run_as_a_launched_one_does(tmp_path, monkeypatch):
    """018-07 AC 6: started only, started then launched, and launched only all agree."""
    fixture_setup(tmp_path, monkeypatch, [])
    ledger(tmp_path, monkeypatch, [
        {"kind": "launch", "run_id": "r1", "goal": "not-a-slice", "host": "claude",
         "unit": "usd", "reserved": 2},
        {"kind": "observe", "run_id": "r1", "session_id": "s1"}])
    records(tmp_path, base(session="s1", amount=2.0))
    results = []
    for rows in ([STARTED], [STARTED, LAUNCHED], [LAUNCHED]):
        passes_repo(tmp_path, *rows)
        results.append(spend.collect()["records"])
    [got] = results[0]
    assert (got["run_id"], got["slice"], got["item_source"], got["amount"]) == (
        "r1", "007-02", "run", 2.0)
    assert (got["activity"], got["activity_source"]) == ("implement", "run")
    assert results[1] == results[0] and results[2] == results[0]
    assert not {"publish", "pr"} & set(got)

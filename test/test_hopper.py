"""Slices 018-05 and 018-07: the hopper adapter."""

import json

from conftest import FIXTURES, git, write

from gauge import hopper

REPO = FIXTURES / "repo"


def test_fixture_passes_summary():
    lines = (REPO / ".hopper/passes.jsonl").read_text().splitlines()
    assert [json.loads(x)["outcome"] for x in lines] == ["started", "launched",
                                                         "claimed-elsewhere"]
    assert not any("verdict" in json.loads(x) for x in lines)
    got = hopper.read(REPO, remote=False)
    assert got["summary"] == {"passes": 2,
                              "outcomes": {"claimed-elsewhere": 1, "launched": 1}}
    launched = next(p for p in got["passes"] if p["outcome"] == "launched")
    assert launched["run_id"] == "a1b2c3d4e5f6" and launched["slice"] == "007-02"
    assert launched["branch"] == "hopper/007-02" and launched["exit"] == 0
    assert launched["publish"] == "draft-opened"
    assert launched["pr"] == "https://github.com/acme/shop/pull/12"
    assert got["warnings"] == []


def test_run_id_falls_back_to_the_launch_command_and_missing_fields_read_null(tmp_path):
    rows = [
        {"slice": "001-01", "outcome": "launched",
         "command": "env PEGBOARD_UNATTENDED=1 PEGBOARD_RUN_ID=abc123 claude -p 'x'"},
        {"slice": "001-02", "run_id": "kept", "command": "env PEGBOARD_RUN_ID=other x"},
        {"at": "2026-12-17T00:00:00Z", "outcome": ["odd"]},
        {"command": "sh -c \"PEGBOARD_RUN_ID='q1' claude -p x\""},
    ]
    write(tmp_path, ".hopper/passes.jsonl", "".join(json.dumps(r) + "\n" for r in rows))
    got = hopper.read(tmp_path, remote=False)["passes"]
    assert [p["run_id"] for p in got] == ["abc123", "kept", None, "q1"]
    summary = hopper.read(tmp_path, remote=False)["summary"]
    assert summary["outcomes"] == {"launched": 1, "unknown": 3}
    assert got[2]["slice"] is None and got[2]["exit"] is None
    assert set(got[0]) == set(hopper.FIELDS)


def passes(tmp_path, *rows):
    write(tmp_path, ".hopper/passes.jsonl", "".join(json.dumps(r) + "\n" for r in rows))
    return hopper.read(tmp_path, remote=False)


def test_publish_and_pr_are_kept_and_null_when_missing(tmp_path):
    got = passes(tmp_path,
                 {"run_id": "a", "outcome": "launched", "publish": "push-failed", "pr": None},
                 {"run_id": "b", "outcome": "launched", "publish": "draft-exists",
                  "pr": "https://example.com/pull/3"},
                 {"run_id": "c", "outcome": "launched"})["passes"]
    assert [(p["publish"], p["pr"]) for p in got] == [
        ("push-failed", None), ("draft-exists", "https://example.com/pull/3"), (None, None)]


def test_an_older_record_keeps_its_verdict(tmp_path):
    old = {"v": 1, "at": "2026-12-01T09:59:00Z", "slice": "007-02", "host": "claude",
           "outcome": "launched", "verdict": "ready", "reasons": [], "branch": "hopper/007-02",
           "run_id": "r1", "command": "claude -p x", "exit": 0}
    got = passes(tmp_path, old, {"outcome": "launched", "run_id": "r2"})["passes"]
    want = {k: v for k, v in old.items() if k != "v"}
    assert got[0] == dict(want, publish=None, pr=None)
    assert got[1]["verdict"] is None


def test_started_then_a_later_line_is_one_pass_reported_as_the_later_line(tmp_path):
    got = passes(tmp_path,
                 {"run_id": "r1", "outcome": "started", "slice": "001-01", "at": "t1"},
                 {"run_id": "r2", "outcome": "claimed-elsewhere", "slice": "001-02"},
                 {"run_id": "r1", "outcome": "launched", "slice": "001-01", "at": "t2",
                  "exit": 0, "publish": "draft-opened", "pr": "u"})
    assert [(p["run_id"], p["outcome"]) for p in got["passes"]] == [
        ("r2", "claimed-elsewhere"), ("r1", "launched")]
    assert (got["passes"][1]["at"], got["passes"][1]["exit"], got["passes"][1]["pr"]) == (
        "t2", 0, "u")
    assert got["summary"] == {"passes": 2,
                              "outcomes": {"claimed-elsewhere": 1, "launched": 1}}


def test_started_then_launch_failed_is_one_pass_that_did_not_launch(tmp_path):
    got = passes(tmp_path,
                 {"run_id": "r1", "outcome": "started", "slice": "001-01"},
                 {"run_id": "r1", "outcome": "launch-failed", "slice": "001-01"},
                 {"run_id": "r2", "outcome": "started", "slice": "001-02"},
                 {"run_id": "r3", "outcome": "launched", "slice": "001-03"})
    assert got["summary"] == {"passes": 3, "outcomes": {"launch-failed": 1, "launched": 1,
                                                        "started": 1}}
    assert hopper.launched(got["passes"]) == {"r2": "001-02", "r3": "001-03"}


def test_one_line_records_as_hopper_001_03_writes_them(tmp_path):
    def line(outcome, **over):
        return {"v": 1, "at": "2026-12-19T10:00:00Z", "slice": "001-01", "host": "claude",
                "outcome": outcome, "reasons": [], "branch": None, "run_id": None,
                "command": None, "exit": None, **over}
    rows = [line("nothing-ready", slice=None),
            line("launch-refused", slice=None, reasons=["001-01: unapproved_ready"]),
            line("claimed-elsewhere", run_id="r1"),
            line("claim-failed", run_id="r2", reasons=["push rejected"]),
            line("launch-failed", run_id="r3", branch="hopper/001-01"),
            line("launched", run_id="r4", branch="hopper/001-01", exit=0,
                 command="env PEGBOARD_UNATTENDED=1 PEGBOARD_RUN_ID=r4 claude -p x")]
    got = passes(tmp_path, *rows)
    want = [{k: v for k, v in r.items() if k != "v"} for r in rows]
    assert got["passes"] == [dict(w, verdict=None, publish=None, pr=None) for w in want]
    assert got["summary"]["passes"] == 6 and got["warnings"] == []
    assert hopper.launched(got["passes"]) == {"r4": "001-01"}


def test_the_run_id_in_the_command_also_pairs_the_two_lines(tmp_path):
    got = passes(tmp_path,
                 {"outcome": "started", "command": "env PEGBOARD_RUN_ID=r1 claude -p x"},
                 {"outcome": "launched", "run_id": "r1"})
    assert got["summary"] == {"passes": 1, "outcomes": {"launched": 1}}


def test_an_unmatched_started_line_is_still_a_started_pass(tmp_path):
    got = passes(tmp_path,
                 {"run_id": "r1", "outcome": "started", "slice": "001-01"},
                 {"run_id": "r2", "outcome": "launched", "slice": "001-02"})
    assert got["summary"] == {"passes": 2, "outcomes": {"launched": 1, "started": 1}}
    assert got["passes"][0]["slice"] == "001-01"


def test_lines_without_a_run_id_or_not_after_a_started_line_are_never_merged(tmp_path):
    got = passes(tmp_path,
                 {"outcome": "started", "slice": "001-01"},
                 {"outcome": "launched", "slice": "001-01"},
                 {"run_id": "", "outcome": "started"}, {"run_id": "", "outcome": "launched"},
                 {"run_id": ["odd"], "outcome": "started"},
                 {"run_id": ["odd"], "outcome": "launched"},
                 {"run_id": "r1", "outcome": "launched"},
                 {"run_id": "r1", "outcome": "launched"},
                 {"run_id": "r2", "outcome": "launched"},
                 {"run_id": "r2", "outcome": "started"})
    assert got["summary"] == {"passes": 10, "outcomes": {"launched": 6, "started": 4}}


def test_claim_branches_from_origin(tmp_path):
    origin = tmp_path / "origin.git"
    git(tmp_path, "init", "-q", "--bare", str(origin))
    work = tmp_path / "work"
    git(tmp_path, "init", "-q", str(work))
    write(work, "a.txt", "x")
    git(work, "add", "-A")
    git(work, "commit", "-qm", "init")
    git(work, "remote", "add", "origin", str(origin))
    for ref in ("hopper/007-02", "hopper/012-01", "feature/x", "hopper/not-a-slice",
                "hopper/007-02-retry", "hopper/007-021"):
        git(work, "push", "-q", "origin", f"HEAD:refs/heads/{ref}")
    got = hopper.read(work)
    assert got["claims"] == [{"slice": "007-02", "branch": "hopper/007-02"},
                             {"slice": "012-01", "branch": "hopper/012-01"}]
    assert got["warnings"] == []


def test_no_remote_gives_no_claims_and_a_warning(tmp_path):
    git(tmp_path, "init", "-q")
    got = hopper.read(tmp_path)
    assert got["claims"] == [] and len(got["warnings"]) == 1


def test_bad_lines_skipped_and_counted_missing_file_gives_nothing(tmp_path):
    assert hopper.read(tmp_path, remote=False) == {
        "passes": [], "claims": [], "summary": {"passes": 0, "outcomes": {}}, "warnings": []}
    write(tmp_path, ".hopper/passes.jsonl", '{"slice": "001-01", "outcome": "not-ready"}\n'
          "{bad\n[]\n")
    got = hopper.read(tmp_path, remote=False)
    assert got["summary"]["passes"] == 1
    assert got["warnings"] == ["hopper: passes.jsonl: skipped 2 unreadable line(s)"]

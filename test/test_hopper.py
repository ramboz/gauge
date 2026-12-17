"""Slice 018-05: the hopper adapter."""

import json

from conftest import FIXTURES, git, write

from gauge import hopper

REPO = FIXTURES / "repo"


def test_fixture_passes_summary():
    got = hopper.read(REPO, remote=False)
    assert got["summary"] == {"passes": 2,
                              "outcomes": {"claimed-elsewhere": 1, "launched": 1}}
    launched = next(p for p in got["passes"] if p["outcome"] == "launched")
    assert launched["run_id"] == "a1b2c3d4e5f6" and launched["slice"] == "007-02"
    assert launched["branch"] == "hopper/007-02" and launched["verdict"] == "ready"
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

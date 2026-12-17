"""Slice 018-04: the servo adapter."""

import json

from conftest import FIXTURES, git, write

from gauge import servo

REPO = FIXTURES / "repo"
LEDGER = FIXTURES / "git-common" / "servo" / "ledger.jsonl"


def test_fixture_run_folds_to_one_record(monkeypatch):
    monkeypatch.setenv("SERVO_LEDGER", str(LEDGER))
    got = servo.read(REPO)
    run = got["runs"]["a1b2c3d4e5f6"]
    assert run["goal"] == "007-02" and run["host"] == "claude" and run["unit"] == "usd"
    assert run["session_ids"] == ["c-run-0001"]
    assert run["settled"] == 1.2 and run["observed"] == 1.2 and run["end"] == "pass"
    assert run["reserved"] == 2.0
    assert got["warnings"] == []


def entries(*rows):
    return "".join(json.dumps(r) + "\n" for r in rows)


def test_fold_keeps_all_sessions_the_highest_observed_and_the_last_non_block_end(tmp_path,
                                                                                   monkeypatch):
    p = write(tmp_path, "ledger.jsonl", entries(
        {"kind": "observe", "run_id": "r1", "spent": 9, "session_id": "early"},
        {"kind": "launch", "run_id": "r1", "goal": "001-01", "host": "copilot",
         "unit": "credits", "reserved": 50},
        {"kind": "observe", "run_id": "r1", "spent": 10, "session_id": "s1", "decision": "block"},
        {"kind": "observe", "run_id": "r1", "spent": 4, "session_id": "s2", "decision": "plateau"},
        {"kind": "observe", "run_id": "r1", "spent": None, "session_id": "s1",
         "decision": "block"},
        {"kind": "observe", "run_id": "ghost", "spent": 3, "session_id": "x"},
        {"kind": "launch", "run_id": "r2", "goal": "001-02", "host": "claude", "unit": "usd",
         "reserved": True},
    ))
    monkeypatch.setenv("SERVO_LEDGER", str(p))
    runs = servo.read(tmp_path)["runs"]
    assert set(runs) == {"r1", "r2"}
    r1 = runs["r1"]
    assert r1["session_ids"] == ["s1", "s2"] and r1["observed"] == 10.0
    assert r1["end"] == "plateau" and r1["settled"] is None
    assert runs["r2"]["reserved"] is None and runs["r2"]["end"] is None


def test_default_ledger_is_in_the_git_common_dir_shared_by_worktrees(tmp_path, monkeypatch):
    monkeypatch.delenv("SERVO_LEDGER", raising=False)
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    write(repo, "a.txt", "x")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "init")
    write(repo, ".git/servo/ledger.jsonl", LEDGER.read_text())
    git(repo, "worktree", "add", "-q", str(tmp_path / "wt"))
    for where in (repo, tmp_path / "wt"):
        assert list(servo.read(where)["runs"]) == ["a1b2c3d4e5f6"], where


def test_gate_logs_count_turns_and_keep_the_last_decision(monkeypatch):
    monkeypatch.setenv("SERVO_LEDGER", str(LEDGER))
    gates = servo.read(REPO)["gates"]
    assert gates == {"c-run-0001": {"turns": 2, "last_decision": "pass"}}


def test_bad_lines_are_skipped_and_counted(tmp_path, monkeypatch):
    p = write(tmp_path, "ledger.jsonl", "not json\n" + LEDGER.read_text() + "[1]\n\n")
    write(tmp_path, ".servo/runs/s9.jsonl", '{"turn": 1, "decision": "block"}\n{oops\n')
    monkeypatch.setenv("SERVO_LEDGER", str(p))
    got = servo.read(tmp_path)
    assert list(got["runs"]) == ["a1b2c3d4e5f6"]
    assert got["gates"]["s9"] == {"turns": 1, "last_decision": "block"}
    assert any("ledger: skipped 2" in w for w in got["warnings"])
    assert any("s9.jsonl: skipped 1" in w for w in got["warnings"])


def test_missing_ledger_and_runs_folder_give_nothing(tmp_path, monkeypatch):
    monkeypatch.setenv("SERVO_LEDGER", str(tmp_path / "absent.jsonl"))
    assert servo.read(tmp_path) == {"runs": {}, "gates": {}, "warnings": []}
    monkeypatch.delenv("SERVO_LEDGER")
    assert servo.read(tmp_path / "not-a-repo") == {"runs": {}, "gates": {}, "warnings": []}


def test_reading_never_writes(tmp_path, monkeypatch):
    p = write(tmp_path, "ledger.jsonl", LEDGER.read_text())
    write(tmp_path, ".servo/runs/s1.jsonl", '{"turn": 1, "decision": "pass"}\n')
    before = {f: f.read_bytes() for f in tmp_path.rglob("*") if f.is_file()}
    monkeypatch.setenv("SERVO_LEDGER", str(p))
    servo.read(tmp_path)
    after = {f: f.read_bytes() for f in tmp_path.rglob("*") if f.is_file()}
    assert after == before


def test_outside_git_the_ledger_is_under_the_project_servo_folder(tmp_path, monkeypatch):
    monkeypatch.delenv("SERVO_LEDGER", raising=False)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    write(tmp_path, "p/.servo/ledger.jsonl", LEDGER.read_text())
    assert list(servo.read(tmp_path / "p")["runs"]) == ["a1b2c3d4e5f6"]

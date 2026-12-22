"""Slice 024-01: a cached statusline line, refreshed in the background."""

import io
import json
import os
import subprocess
import sys
import time

import pytest
from conftest import ROOT, git
from test_statusline import TODAY, claude, make_repo, setup

from gauge import cli, statusline

LIVE = "gauge · checkout-v2 1/2 · ⚪ unknown · claude $1.50 + copilot 5.0 credits"


@pytest.fixture
def repo(tmp_path, monkeypatch):
    r = make_repo(tmp_path)
    setup(tmp_path, monkeypatch, r)
    return r


@pytest.fixture
def spawned(monkeypatch):
    """Records the refreshes the reader starts instead of starting them."""
    calls = []
    monkeypatch.setattr(statusline, "_spawn", lambda text, today: calls.append(text))
    return calls


def read(capsys, monkeypatch, payload):
    monkeypatch.setattr(sys, "stdin", io.StringIO(
        payload if isinstance(payload, str) else json.dumps(payload)))
    code = cli.main(["statusline", "--today", TODAY.isoformat()])
    out = capsys.readouterr()
    assert code == 0 and out.err == "", out.err
    return out.out


def entry(repo, branch="main"):
    return statusline.cache_dir() / f"{statusline.cache_key('acme/shop', branch)}.json"


def seed(repo, line, age_s, branch="main"):
    path = entry(repo, branch)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"line": line, "at": time.time() - age_s}))
    return path


def lock(repo, age_s, branch="main"):
    path = entry(repo, branch).with_suffix(".lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("")
    os.utime(path, (time.time() - age_s, time.time() - age_s))
    return path


# AC 1: the cache lives under <user cache>/gauge/statusline/
def test_cache_dir_is_in_the_user_cache(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
    assert statusline.cache_dir() == tmp_path / "xdg" / "gauge" / "statusline"
    monkeypatch.delenv("XDG_CACHE_HOME")
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    assert statusline.cache_dir() == tmp_path / "home" / ".cache" / "gauge" / "statusline"


# AC 1: one line per project and branch
def test_key_differs_by_project_and_branch():
    keys = {statusline.cache_key(p, b) for p in ("a/x", "a/y") for b in ("main", "dev")}
    assert len(keys) == 4


# AC 4: no line yet prints the placeholder and starts one refresh
def test_missing_prints_placeholder_and_starts_a_refresh(repo, spawned, capsys, monkeypatch):
    assert read(capsys, monkeypatch, claude(repo)) == "gauge · acme/shop · …\n"
    assert len(spawned) == 1 and json.loads(spawned[0])["workspace"]["project_dir"]
    assert not entry(repo).exists()  # the reader never writes the line


# AC 2 and AC 8: a fresh line prints as it is, with no cost.py, jig or git log
def test_fresh_line_prints_without_any_work(repo, spawned, capsys, monkeypatch):
    seed(repo, LIVE, 60)
    from gauge import history, jig, spend

    def boom(*a, **k):
        raise AssertionError("no work on a fresh read")
    for mod, name in ((spend, "collect"), (jig, "read"), (history, "series")):
        monkeypatch.setattr(mod, name, boom)
    runs = []
    real = subprocess.run
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: runs.append(a[0]) or real(*a, **k))
    start = time.monotonic()
    assert read(capsys, monkeypatch, claude(repo)) == LIVE + "\n"
    assert time.monotonic() - start < 0.5
    assert spawned == [] and len(runs) <= 1 and all(r[0] == "git" for r in runs)


# AC 3: a stale line shows its age and starts one refresh
@pytest.mark.parametrize("age_s,suffix", [(15 * 60, "15m"), (20 * 60, "20m"),
                                          (2 * 3600 + 5, "2h"), (3 * 86400, "3d")])
def test_stale_line_shows_its_age(repo, spawned, capsys, monkeypatch, age_s, suffix):
    seed(repo, LIVE, age_s)
    assert read(capsys, monkeypatch, claude(repo)) == f"{LIVE} · {suffix}\n"
    assert len(spawned) == 1


# AC 2: just under the window is still fresh
def test_just_under_fifteen_minutes_is_fresh(repo, spawned, capsys, monkeypatch):
    seed(repo, LIVE, 15 * 60 - 5)
    assert read(capsys, monkeypatch, claude(repo)) == LIVE + "\n"
    assert spawned == []


# AC 1: another branch has its own line
def test_another_branch_is_its_own_key(repo, spawned, capsys, monkeypatch):
    seed(repo, LIVE, 60)
    git(repo, "checkout", "-q", "-b", "dev")
    assert read(capsys, monkeypatch, claude(repo)) == "gauge · acme/shop · …\n"


# AC 6: a running refresh blocks a second one; an abandoned lock does not
def test_a_live_lock_blocks_a_second_refresh(repo, spawned, capsys, monkeypatch):
    seed(repo, LIVE, 20 * 60)
    lock(repo, 60)
    read(capsys, monkeypatch, claude(repo))
    assert spawned == []


def test_an_abandoned_lock_does_not_block(repo, spawned, capsys, monkeypatch):
    seed(repo, LIVE, 20 * 60)
    lock(repo, 11 * 60)
    read(capsys, monkeypatch, claude(repo))
    assert len(spawned) == 1


# AC 5: a refresh computes the line as spec 022 does and replaces the cache atomically
def test_refresh_writes_the_live_line(repo, capsys):
    seed(repo, "old line", 20 * 60)
    statusline.refresh(json.dumps(claude(repo)), TODAY)
    data = json.loads(entry(repo).read_text())
    assert data["line"] == LIVE and time.time() - data["at"] < 60
    assert sorted(p.name for p in statusline.cache_dir().iterdir()) == [entry(repo).name]
    assert capsys.readouterr().out == ""


def test_refresh_replaces_with_os_replace(repo, monkeypatch):
    moves = []
    real = os.replace
    monkeypatch.setattr(os, "replace", lambda a, b: moves.append((a, b)) or real(a, b))
    statusline.refresh(json.dumps(claude(repo)), TODAY)
    [(src, dst)] = moves
    assert os.path.dirname(str(src)) == os.path.dirname(str(dst)) == str(statusline.cache_dir())


# AC 6: a refresh with a live lock does nothing; with an abandoned one it runs
def test_refresh_honours_the_lock(repo):
    seed(repo, "old line", 20 * 60)
    lock(repo, 60)
    statusline.refresh(json.dumps(claude(repo)), TODAY)
    assert json.loads(entry(repo).read_text())["line"] == "old line"
    lock(repo, 11 * 60)
    statusline.refresh(json.dumps(claude(repo)), TODAY)
    assert json.loads(entry(repo).read_text())["line"] == LIVE
    assert not entry(repo).with_suffix(".lock").exists()


# AC 7: a failed refresh keeps the old line, prints nothing and frees the lock
def test_failed_refresh_keeps_the_old_line(repo, monkeypatch, capsys):
    path = seed(repo, "old line", 20 * 60)
    before = path.read_text()

    def boom(*a, **k):
        raise RuntimeError("boom")
    monkeypatch.setattr(statusline, "build", boom)
    statusline.refresh(json.dumps(claude(repo)), TODAY)
    assert path.read_text() == before
    out = capsys.readouterr()
    assert out.out == "" and out.err == ""
    # the lock stays as a back-off: no refresh for LOCK_ABANDONED, not one per message
    assert path.with_suffix(".lock").exists()


# review follow-up: after a failed refresh, stale reads start no new refresh for a while
def test_failed_refresh_backs_off(repo, monkeypatch, capsys, spawned):
    seed(repo, "old line", 20 * 60)

    def boom(*a, **k):
        raise RuntimeError("boom")
    monkeypatch.setattr(statusline, "build", boom)
    statusline.refresh(json.dumps(claude(repo)), TODAY)
    read(capsys, monkeypatch, claude(repo))
    assert spawned == []


# review follow-up: a refresh removes only its own temp file and its own lock
def test_refresh_leaves_other_refreshes_files_alone(repo, monkeypatch):
    other_tmp = entry(repo).with_name(entry(repo).stem + ".99999.tmp")
    other_tmp.parent.mkdir(parents=True, exist_ok=True)
    other_tmp.write_text("{}")
    real_build = statusline.build

    def build_then_lose_the_lock(*a, **k):
        line = real_build(*a, **k)
        lk = entry(repo).with_suffix(".lock")
        lk.unlink()
        lk.write_text("someone else")  # another refresh took over meanwhile
        return line
    monkeypatch.setattr(statusline, "build", build_then_lose_the_lock)
    statusline.refresh(json.dumps(claude(repo)), TODAY)
    assert other_tmp.exists()
    assert entry(repo).with_suffix(".lock").read_text() == "someone else"


# review follow-up: a refresh that cannot start still shows the stale line
def test_spawn_failure_still_prints_the_line(repo, monkeypatch, capsys):
    seed(repo, LIVE, 20 * 60)

    def boom(*a, **k):
        raise OSError("E2BIG")
    monkeypatch.setattr(statusline, "_spawn", boom)
    assert read(capsys, monkeypatch, claude(repo)) == f"{LIVE} · 20m\n"


# review follow-up: a tampered cache entry is treated as missing, never a traceback
def test_tampered_cache_entry_is_missing(repo, spawned, capsys, monkeypatch):
    path = entry(repo)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"line": 5, "at": time.time()}))
    assert read(capsys, monkeypatch, claude(repo)) == "gauge · acme/shop · …\n"


# AC 9: outside a project and on bad input: nothing, no cache, no refresh
@pytest.mark.parametrize("payload", ["", "not json", {"cwd": "/nowhere"}])
def test_outside_and_bad_input_print_nothing(repo, spawned, capsys, monkeypatch, payload):
    assert read(capsys, monkeypatch, payload) == ""
    assert spawned == [] and not statusline.cache_dir().exists()


# AC 9: the live line is unchanged (--live is spec 022's path, used by the refresh)
def test_live_flag_is_spec_022(repo, capsys, monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(claude(repo))))
    assert cli.main(["statusline", "--live", "--today", TODAY.isoformat()]) == 0
    assert capsys.readouterr().out == LIVE + "\n"
    assert not statusline.cache_dir().exists()


# AC 4 and AC 5 end to end: the real detached refresh fills the cache
def test_real_background_refresh_fills_the_cache(repo, tmp_path):
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    args = [sys.executable, str(ROOT / "bin" / "gauge"), "statusline", "--today",
            TODAY.isoformat()]
    first = subprocess.run(args, input=json.dumps(claude(repo)), env=env,
                           capture_output=True, text=True, timeout=30)
    assert (first.returncode, first.stdout, first.stderr) == (0, "gauge · acme/shop · …\n", "")
    deadline = time.monotonic() + 60
    while not entry(repo).exists() and time.monotonic() < deadline:
        time.sleep(0.2)
    second = subprocess.run(args, input=json.dumps(claude(repo)), env=env,
                            capture_output=True, text=True, timeout=30)
    assert second.stdout == LIVE + "\n"


# AC 5: the refresh runs detached, in its own session, with no pipes to the statusline
def test_spawn_detaches_the_refresh(monkeypatch):
    seen = {}

    class Fake:
        def __init__(self, cmd, **kw):
            seen.update(kw, cmd=cmd)
    monkeypatch.setattr(subprocess, "Popen", Fake)
    statusline._spawn('{"cwd": "/x"}', TODAY)
    assert seen["start_new_session"] is True
    assert all(seen[k] == subprocess.DEVNULL for k in ("stdin", "stdout", "stderr"))
    assert seen["cmd"][2:4] == ["statusline", "--refresh"]
    assert seen["cmd"][1].endswith("bin/gauge") and os.path.isfile(seen["cmd"][1])


# review follow-up: a refresh sweeps temp files that crashed refreshes left behind
def test_refresh_sweeps_old_temp_files(repo):
    folder = statusline.cache_dir()
    folder.mkdir(parents=True, exist_ok=True)
    old, new = folder / "k.1-1.tmp", folder / "k.2-2.tmp"
    for f in (old, new):
        f.write_text("{}")
    past = time.time() - statusline.LOCK_ABANDONED - 60
    os.utime(old, (past, past))
    statusline.refresh(json.dumps(claude(repo)), TODAY)
    assert not old.exists() and new.exists()

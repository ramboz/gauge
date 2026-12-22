"""Slice 022-01: `gauge statusline` prints the current release's health."""

import io
import json
import shutil
import sys
from datetime import date, timedelta

import pytest
from conftest import FIXTURES, git, write

from gauge import cli

TODAY = date(2026, 12, 18)
RECENT = "2026-12-10T12:00:00+00:00"
OLD = "2026-06-01T12:00:00+00:00"  # more than 90 days before TODAY


def make_repo(tmp_path, when=RECENT, branch="main"):
    """The pegboard fixture's docs in a git repo of their own, committed at `when`."""
    repo = tmp_path / "shop"
    shutil.copytree(FIXTURES / "repo" / "docs", repo / "docs")
    git(tmp_path, "init", "-q", "-b", "main", str(repo))
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "init", date=when)
    if branch != "main":
        git(repo, "checkout", "-q", "-b", branch)
    return repo


def setup(tmp_path, monkeypatch, repo, records=None, fail=False):
    """Registry for `repo` as acme/shop, and a stand-in cost.py that logs its argv."""
    lines = (FIXTURES / "cost-records.jsonl").read_text().split("\n") if records is None \
        else [json.dumps(r) for r in records]
    out = []
    for line in lines:
        if line.strip():
            rec = json.loads(line)
            if rec.get("cwd") == "/w/shop":
                rec["cwd"] = str(repo)
            out.append(json.dumps(rec))
    data = write(tmp_path, "records.jsonl", "\n".join(out) + ("\n" if out else ""))
    argv_log = tmp_path / "argv.json"
    script = write(tmp_path, "cost.py", "import json, sys\n"
                   f"json.dump(sys.argv[1:], open({str(argv_log)!r}, 'w'))\n"
                   + ("sys.exit(3)\n" if fail else
                      f"sys.stdout.write(open({str(data)!r}).read())\n"))
    reg = write(tmp_path, "config.json", json.dumps(
        {"version": 1, "projects": [{"id": "acme/shop", "path": str(repo)}]}))
    monkeypatch.setenv("GAUGE_COST_PY", str(script))
    monkeypatch.setenv("GAUGE_CONFIG", str(reg))
    monkeypatch.setenv("SERVO_LEDGER", str(tmp_path / "no-ledger.jsonl"))
    monkeypatch.setenv("GAUGE_JIG", "/nonexistent/jig")
    monkeypatch.delenv("NO_COLOR", raising=False)
    return argv_log


def line(capsys, monkeypatch, stdin):
    payload = stdin if isinstance(stdin, str) else json.dumps(stdin)
    monkeypatch.setattr(sys, "stdin", io.StringIO(payload))
    code = cli.main(["statusline", "--live", "--today", TODAY.isoformat()])
    out = capsys.readouterr()
    assert code == 0 and out.err == "", out.err
    return out.out


def claude(folder, key="project_dir"):
    """The statusline JSON Claude Code sends, trimmed to what gauge reads."""
    ws = {"current_dir": str(folder)}
    if key == "project_dir":
        ws["project_dir"] = str(folder)
        return {"cwd": "/elsewhere", "workspace": ws, "session_id": "s"}
    return {"cwd": str(folder), "session_id": "s"}


V2_SPEND = "claude $1.50 + copilot 5.0 credits"


# AC 1, AC 2 (single open release), AC 3
def test_release_line_for_the_only_open_release(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path)
    setup(tmp_path, monkeypatch, repo)
    assert line(capsys, monkeypatch, claude(repo)) == (
        f"gauge · checkout-v2 1/2 · ⚪ unknown · {V2_SPEND}\n")


# AC 1: project_dir first, else cwd; a subfolder belongs to its project
def test_cwd_fallback_and_subfolder(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path)
    setup(tmp_path, monkeypatch, repo)
    got = line(capsys, monkeypatch, claude(repo / "docs", key="cwd"))
    assert got.startswith("gauge · checkout-v2 1/2 · ")


# AC 3: NO_COLOR gives the RAG colour as a word
def test_no_color_spells_the_rag(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path)
    setup(tmp_path, monkeypatch, repo)
    monkeypatch.setenv("NO_COLOR", "1")
    assert line(capsys, monkeypatch, claude(repo)) == (
        f"gauge · checkout-v2 1/2 · gray unknown · {V2_SPEND}\n")


# AC 3: no spend recorded for the release
def test_no_spend(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path)
    setup(tmp_path, monkeypatch, repo, records=[])
    assert line(capsys, monkeypatch, claude(repo)).endswith(" · ⚪ unknown · no spend\n")


def two_open_releases(repo):
    write(repo, "docs/releases/payments.md",
          "# Release Plan: Payments\n\n## Status\n\n`candidate`\n")
    write(repo, "docs/specs/009-pay/spec.md", "---\nstatus: ready\nrelease: payments\n---\n")
    write(repo, "docs/specs/009-pay/slice-01-card.md", "---\nstatus: ready\n---\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "payments", date=RECENT)


# AC 2: a hopper claim branch names its slice's release
def test_claim_branch_picks_its_release(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path)
    two_open_releases(repo)
    git(repo, "checkout", "-q", "-b", "hopper/009-01")
    setup(tmp_path, monkeypatch, repo)
    assert line(capsys, monkeypatch, claude(repo)).startswith("gauge · payments 0/1 · ")


# AC 2 and AC 4: two open releases and no claim branch give the project line
def test_project_line_when_no_single_release(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path)
    two_open_releases(repo)
    setup(tmp_path, monkeypatch, repo)
    assert line(capsys, monkeypatch, claude(repo)) == (
        "gauge · acme/shop · claude $1.50 + copilot 5.0 credits + codex 9,000 tokens\n")


# AC 2: a claim branch whose slice has no release falls through to the rules after it
def test_claim_branch_without_release_falls_through(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path, branch="hopper/999-01")
    setup(tmp_path, monkeypatch, repo)
    assert line(capsys, monkeypatch, claude(repo)).startswith("gauge · checkout-v2 1/2 · ")


# AC 5: cost.py is asked only for the window; a recent project is not capped
def test_window_is_passed_to_cost_py(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path)
    two_open_releases(repo)  # the project line: its spend window is the 90-day cap
    argv = setup(tmp_path, monkeypatch, repo)
    got = line(capsys, monkeypatch, claude(repo))
    args = json.loads(argv.read_text())
    assert args[args.index("--since") + 1] == (TODAY - timedelta(days=90)).isoformat()
    assert not got.rstrip("\n").endswith(" · 90d")


# AC 5: a release older than the window is marked
def test_release_older_than_the_window_is_marked(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path, when=OLD)
    setup(tmp_path, monkeypatch, repo)
    got = line(capsys, monkeypatch, claude(repo))
    assert got.startswith("gauge · checkout-v2 1/2 · ") and got.endswith(" · 90d\n")


# AC 5: so is the project line, when the project has history before the window
def test_project_line_older_than_the_window_is_marked(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path, when=OLD)
    two_open_releases(repo)
    setup(tmp_path, monkeypatch, repo)
    assert line(capsys, monkeypatch, claude(repo)).endswith(" · 90d\n")


# AC 6: outside every registered project, nothing
def test_outside_the_registry_prints_nothing(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path)
    setup(tmp_path, monkeypatch, repo)
    assert line(capsys, monkeypatch, claude(tmp_path / "other")) == ""


# AC 6: no registry at all, nothing
def test_no_registry_prints_nothing(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path)
    setup(tmp_path, monkeypatch, repo)
    monkeypatch.setenv("GAUGE_CONFIG", str(tmp_path / "missing.json"))
    assert line(capsys, monkeypatch, claude(repo)) == ""


# AC 6: cost.py failing keeps the rest of the line
def test_cost_py_failing_reads_spend_unknown(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path)
    setup(tmp_path, monkeypatch, repo, fail=True)
    assert line(capsys, monkeypatch, claude(repo)) == (
        "gauge · checkout-v2 1/2 · ⚪ unknown · spend ?\n")


# AC 7: read-only
def test_writes_nothing(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path)
    setup(tmp_path, monkeypatch, repo)
    before = sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*")
                    if "argv.json" not in p.name)
    head = git(repo, "rev-parse", "HEAD")
    line(capsys, monkeypatch, claude(repo))
    after = sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*")
                   if "argv.json" not in p.name)
    assert before == after
    assert git(repo, "status", "--porcelain") == ""
    assert git(repo, "rev-parse", "HEAD") == head


# AC 8: bad input prints nothing, without a traceback
@pytest.mark.parametrize("stdin", ["", "not json", "[]", "null", '{"cwd": 3}',
                                   '{"workspace": "x"}'])
def test_bad_input_prints_nothing(tmp_path, monkeypatch, capsys, stdin):
    repo = make_repo(tmp_path)
    setup(tmp_path, monkeypatch, repo)
    assert line(capsys, monkeypatch, stdin) == ""


# AC 8: an unexpected failure inside gauge still prints no traceback
def test_internal_error_prints_nothing(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path)
    setup(tmp_path, monkeypatch, repo)
    from gauge import jig

    def boom(*a, **k):
        raise RuntimeError("boom")
    monkeypatch.setattr(jig, "read", boom)
    assert line(capsys, monkeypatch, claude(repo)) == ""


# AC 5: spend starts at the release's first link when that is inside the window
def test_spend_starts_at_the_release_start(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path, when="2026-12-05T12:00:00+00:00")
    argv = setup(tmp_path, monkeypatch, repo)
    line(capsys, monkeypatch, claude(repo))
    args = json.loads(argv.read_text())
    assert args[args.index("--since") + 1] == "2026-12-05"


# AC 2: the branch is the session's cwd (a worktree), not the project's checkout
def test_branch_comes_from_cwd_before_project_dir(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path)
    two_open_releases(repo)
    tree = repo / "wt"
    git(repo, "worktree", "add", "-q", "-b", "hopper/009-01", str(tree))
    setup(tmp_path, monkeypatch, repo)
    payload = {"cwd": str(tree), "workspace": {"project_dir": str(repo)}}
    assert line(capsys, monkeypatch, payload).startswith("gauge · payments 0/1 · ")


# AC 2: a claim branch wins over the project's single open release
def test_claim_branch_wins_over_the_single_open_release(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path)
    write(repo, "docs/specs/010-ops/spec.md", "---\nstatus: ready\nrelease: ops\n---\n")
    write(repo, "docs/specs/010-ops/slice-01-x.md", "---\nstatus: ready\n---\n")
    write(repo, "docs/releases/ops.md", "# Release Plan: Ops\n\n## Status\n\n`shipped`\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "ops", date=RECENT)
    git(repo, "checkout", "-q", "-b", "hopper/010-01")
    setup(tmp_path, monkeypatch, repo)
    assert line(capsys, monkeypatch, claude(repo)).startswith("gauge · ops 0/1 · — closed")


# AC 2: closed releases don't count as open; a spec-linked release with no plan does
def test_closed_releases_are_not_open_but_unplanned_ones_are(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path)
    write(repo, "docs/releases/checkout-v2.md",
          "# Release Plan: Checkout v2\n\n## Status\n\n`shipped`\n")
    write(repo, "docs/specs/010-ops/spec.md", "---\nstatus: ready\nrelease: ops\n---\n")
    write(repo, "docs/specs/010-ops/slice-01-x.md", "---\nstatus: ready\n---\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "ship v2, start ops", date=RECENT)
    setup(tmp_path, monkeypatch, repo)
    assert line(capsys, monkeypatch, claude(repo)).startswith("gauge · ops 0/1 · ")


# AC 3: a real forecast tier shows its colour
def test_a_forecast_tier_shows_its_colour(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path, when="2026-12-01T12:00:00+00:00")
    write(repo, "docs/specs/007-cart/slice-02-totals.md", "---\nstatus: done\n---\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "done", date="2026-12-08T12:00:00+00:00")
    setup(tmp_path, monkeypatch, repo)
    reg = json.loads(open(__import__("os").environ["GAUGE_CONFIG"]).read())
    reg["projects"][0]["deadline"] = "2027-03-01"
    write(tmp_path, "config.json", json.dumps(reg))
    got = line(capsys, monkeypatch, claude(repo))
    assert got.startswith("gauge · checkout-v2 2/2 · ") and " unknown " not in got
    monkeypatch.setenv("NO_COLOR", "1")
    plain = line(capsys, monkeypatch, claude(repo))
    word = plain.split(" · ")[2].split(" ")[0]
    assert word in ("green", "amber", "red", "gray")
    from gauge.statusline import DOT
    assert got.split(" · ")[2].split(" ")[0] == DOT.get(word, word)


# AC 6: any failure while gathering spend reads `spend ?`, never a blank line
def test_any_spend_failure_reads_spend_unknown(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path)
    setup(tmp_path, monkeypatch, repo)
    from gauge import spend

    def boom(*a, **k):
        raise RuntimeError("boom")
    monkeypatch.setattr(spend, "collect", boom)
    assert line(capsys, monkeypatch, claude(repo)).endswith(" · spend ?\n")

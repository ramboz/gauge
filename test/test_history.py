"""Slice 020-01: release progress history from git."""

from datetime import datetime, timezone

from conftest import git, write

from gauge import history
from gauge.forecast import forecast

NOW = datetime(2026, 12, 18, tzinfo=timezone.utc)


def spec(root, num, release):
    rel = f"release: {release}\n" if release else ""
    write(root, f"docs/specs/{num}-x/spec.md", f"---\nstatus: ready\n{rel}---\n\n# {num}\n")


def sl(root, num, mm, status):
    line = f"status: {status}\n" if status is not None else ""
    write(root, f"docs/specs/{num}-x/slice-{mm}-s.md", f"---\n{line}---\n\n# {num}-{mm}\n")


def commit(root, msg, when):
    git(root, "add", "-A")
    git(root, "commit", "-qm", msg, date=when)


def points(series, rel):
    return [(p["at"], p["done"], p["total"]) for p in series[rel]]


def scripted(tmp_path):
    root = tmp_path / "r"
    git(tmp_path, "init", "-q", str(root))
    spec(root, "001", "alpha")
    sl(root, "001", "01", "ready")
    sl(root, "001", "02", "draft")
    sl(root, "001", "03", None)
    spec(root, "002", "beta")
    sl(root, "002", "01", "ready")
    commit(root, "start", "2026-12-01T10:00:00+00:00")
    sl(root, "001", "01", "done")
    commit(root, "001-01 done", "2026-12-02T10:00:00+00:00")
    write(root, "docs/specs/001-x/slice-02-s.md", "---\nstatus: draft\n---\n\n# edited\n")
    commit(root, "body only", "2026-12-03T10:00:00+00:00")
    sl(root, "001", "01", "ready")
    commit(root, "reopen", "2026-12-04T10:00:00+00:00")
    spec(root, "002", "alpha")
    commit(root, "002 moves to alpha", "2026-12-05T12:00:00+02:00")
    sl(root, "002", "01", "done")
    commit(root, "002-01 done", "2026-12-06T10:00:00+00:00")
    return root


def test_scripted_series_with_reopen_and_a_release_move(tmp_path):
    got = history.series(scripted(tmp_path), now=NOW)
    assert got["warnings"] == []
    assert points(got["series"], "alpha") == [
        ("2026-12-01T10:00:00Z", 0, 3),
        ("2026-12-02T10:00:00Z", 1, 3),
        ("2026-12-04T10:00:00Z", 0, 3),
        ("2026-12-05T10:00:00Z", 0, 4),
        ("2026-12-06T10:00:00Z", 1, 4),
    ]
    assert points(got["series"], "beta") == [
        ("2026-12-01T10:00:00Z", 0, 1),
        ("2026-12-05T10:00:00Z", 0, 0),
    ]


def test_history_window_starts_from_the_state_before_it(tmp_path):
    root = scripted(tmp_path)
    got = history.series(root, history_days=1, now=datetime(2026, 12, 6, 12, tzinfo=timezone.utc))
    # the state at the window's start is the first point (bug 003)
    assert points(got["series"], "alpha") == [("2026-12-05T12:00:00Z", 0, 4),
                                              ("2026-12-06T10:00:00Z", 1, 4)]
    got = history.series(root, history_days=13, now=datetime(2026, 12, 14, 12,
                                                              tzinfo=timezone.utc))
    assert points(got["series"], "alpha")[:2] == [("2026-12-01T12:00:00Z", 0, 3),
                                                  ("2026-12-02T10:00:00Z", 1, 3)]


def test_reads_only_and_ignores_uncommitted_work(tmp_path):
    root = scripted(tmp_path)
    sl(root, "001", "02", "done")
    before = git(root, "status", "--porcelain")
    got = history.series(root, now=NOW)
    assert points(got["series"], "alpha")[-1] == ("2026-12-06T10:00:00Z", 1, 4)
    assert git(root, "status", "--porcelain") == before


def test_a_project_below_the_git_top_level(tmp_path):
    top = tmp_path / "mono"
    git(tmp_path, "init", "-q", str(top))
    root = top / "apps" / "shop"
    spec(root, "001", "alpha")
    sl(root, "001", "01", "done")
    commit(top, "add", "2026-12-01T10:00:00+00:00")
    got = history.series(root, now=NOW)
    assert points(got["series"], "alpha") == [("2026-12-01T10:00:00Z", 1, 1)]


def test_release_with_no_slices_and_no_git(tmp_path):
    root = tmp_path / "r"
    git(tmp_path, "init", "-q", str(root))
    spec(root, "001", "empty")
    commit(root, "spec only", "2026-12-01T10:00:00+00:00")
    assert "empty" not in history.series(root, now=NOW)["series"]  # read as []
    plain = tmp_path / "plain"
    plain.mkdir()
    got = history.series(plain, now=NOW)
    assert got["series"] == {} and len(got["warnings"]) == 1


def test_a_status_change_that_keeps_the_counts_still_adds_a_point(tmp_path):
    root = tmp_path / "r"
    git(tmp_path, "init", "-q", str(root))
    spec(root, "001", "alpha")
    sl(root, "001", "01", "draft")
    commit(root, "start", "2026-12-01T10:00:00+00:00")
    sl(root, "001", "01", "ready")
    commit(root, "ready", "2026-12-02T10:00:00+00:00")
    got = history.series(root, now=NOW)
    assert points(got["series"], "alpha") == [("2026-12-01T10:00:00Z", 0, 1),
                                              ("2026-12-02T10:00:00Z", 0, 1)]


def test_only_frontmatter_counts_and_a_specs_own_status_adds_no_point(tmp_path):
    root = tmp_path / "r"
    git(tmp_path, "init", "-q", str(root))
    spec(root, "001", "alpha")
    sl(root, "001", "01", "ready")
    commit(root, "start", "2026-12-01T10:00:00+00:00")
    write(root, "docs/specs/001-x/slice-01-s.md",
          "---\nstatus: ready\n---\n\nExample:\n\nstatus: done\n")
    write(root, "docs/specs/001-x/spec.md",
          "---\nstatus: done\nrelease: alpha\n---\n\nrelease: other\n")
    commit(root, "body examples and spec status", "2026-12-02T10:00:00+00:00")
    got = history.series(root, now=NOW)["series"]
    assert set(got) == {"alpha"}
    assert points(got, "alpha") == [("2026-12-01T10:00:00Z", 0, 1)]


def test_deleting_a_status_line_and_crlf_and_merges(tmp_path):
    root = tmp_path / "r"
    git(tmp_path, "init", "-q", "-b", "main", str(root))
    spec(root, "001", "alpha")
    sl(root, "001", "01", "done")
    sl(root, "001", "02", "ready")
    commit(root, "start", "2026-12-01T10:00:00+00:00")
    write(root, "docs/specs/001-x/slice-01-s.md", "---\n---\n\n# no status now\n")
    write(root, "docs/specs/001-x/slice-02-s.md", "---\r\nstatus: done\r\n---\r\n")
    commit(root, "drop one status, crlf done", "2026-12-02T10:00:00+00:00")
    git(root, "checkout", "-q", "-b", "side")
    sl(root, "001", "01", "done")
    commit(root, "side: done", "2026-12-03T10:00:00+00:00")
    git(root, "checkout", "-q", "main")
    sl(root, "001", "03", "ready")
    commit(root, "main: new slice", "2026-12-04T10:00:00+00:00")
    git(root, "merge", "-q", "--no-ff", "-m", "merge side", "side",
        date="2026-12-05T10:00:00+00:00")
    got = points(history.series(root, now=NOW)["series"], "alpha")
    assert got == [("2026-12-01T10:00:00Z", 1, 2), ("2026-12-02T10:00:00Z", 1, 2),
                   ("2026-12-04T10:00:00Z", 1, 3), ("2026-12-05T10:00:00Z", 2, 3)]


def test_a_release_that_is_not_a_safe_slug_is_ignored(tmp_path):
    root = tmp_path / "r"
    git(tmp_path, "init", "-q", str(root))
    spec(root, "001", "Bad Slug/..")
    sl(root, "001", "01", "done")
    commit(root, "start", "2026-12-01T10:00:00+00:00")
    assert history.series(root, now=NOW)["series"] == {}


def test_an_idle_release_keeps_its_state_from_before_the_window(tmp_path):
    """B-idle-release-history: no change inside the window must not read as no history."""
    root = tmp_path / "r"
    git(tmp_path, "init", "-q", str(root))
    spec(root, "001", "r1")
    sl(root, "001", "01", "done")
    sl(root, "001", "02", "ready")
    sl(root, "001", "03", "ready")
    commit(root, "start", "2026-03-10T10:00:00+00:00")
    series = history.series(root, now=NOW)["series"].get("r1", [])
    assert [(p["at"], p["done"], p["total"]) for p in series] == [
        ("2026-08-20T00:00:00Z", 1, 3), ("2026-12-18T00:00:00Z", 1, 3)]
    fc = forecast(series, "2026-12-01", None, NOW.date())
    assert (fc["forecast"], fc["reason"]) == ("at_risk", "deadline-passed")

"""Slice 018-02: the jig v3 adapter."""

import json
import shutil
import stat

from conftest import FIXTURES, git, write

from gauge import jig

REPO = FIXTURES / "repo"


def fake_jig(tmp_path, payload, code=0):
    p = tmp_path / "fakejig"
    p.write_text("#!/bin/sh\n" + f"cat <<'EOF'\n{payload}\nEOF\nexit {code}\n")
    p.chmod(p.stat().st_mode | stat.S_IEXEC)
    return str(p)


def common(spec_list):
    keys = ("id", "path", "status", "release")
    return [({k: s[k] for k in keys},
             [{k: x[k] for k in ("id", "path", "status")} for x in s["slices"]])
            for s in spec_list]


def test_uses_jig_status_json_v1_and_ignores_unknown_keys(tmp_path, monkeypatch):
    data = json.loads((REPO / "jig-status.json").read_text())
    data["specs"][0]["new_field"] = "x"
    data["specs"][0]["slices"][0]["status"] = "ready"  # differs from the files on purpose
    monkeypatch.setenv("GAUGE_JIG", fake_jig(tmp_path, json.dumps(data)))
    got = jig.read(REPO)
    assert got["source"] == "jig status --json"
    assert got["specs"][0]["slices"][0]["status"] == "ready"
    assert "new_field" not in got["specs"][0]
    assert set(got["specs"][0]["slices"][0]) == {"id", "path", "status"}
    assert got["warnings"] == []


def test_other_versions_fall_back_with_a_warning(tmp_path, monkeypatch):
    monkeypatch.setenv("GAUGE_JIG", fake_jig(tmp_path, '{"version": 2, "specs": []}'))
    got = jig.read(REPO)
    assert got["source"] == "frontmatter"
    assert any("version 2" in w for w in got["warnings"])
    assert len(got["specs"]) == 2


def test_version_must_be_the_integer_1(tmp_path, monkeypatch):
    for v in ("true", "1.0", '"1"'):
        monkeypatch.setenv("GAUGE_JIG", fake_jig(tmp_path, '{"version": %s, "specs": []}' % v))
        assert jig.read(REPO)["source"] == "frontmatter", v


def test_done_at_ignores_the_users_diff_prefix_setting(tmp_path, monkeypatch):
    monkeypatch.setenv("GAUGE_JIG", "/nonexistent/jig")
    repo = tmp_path / "r"
    shutil.copytree(REPO / "docs", repo / "docs")
    git(repo, "init", "-q")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "add", date="2026-10-01T09:00:00Z")
    for k, v in {"GIT_CONFIG_COUNT": "2", "GIT_CONFIG_KEY_0": "diff.noprefix",
                 "GIT_CONFIG_VALUE_0": "true", "GIT_CONFIG_KEY_1": "color.diff",
                 "GIT_CONFIG_VALUE_1": "always"}.items():
        monkeypatch.setenv(k, v)
    got = {x["id"]: x for x in jig.read(repo)["slices"]}
    assert got["007-01"]["done_at"] == "2026-10-01T09:00:00Z"


def test_failing_jig_falls_back(tmp_path, monkeypatch):
    monkeypatch.setenv("GAUGE_JIG", fake_jig(tmp_path, "boom", code=3))
    got = jig.read(REPO)
    assert got["source"] == "frontmatter"
    assert got["warnings"]


def test_frontmatter_matches_jig_status_json_on_the_fixture(monkeypatch):
    monkeypatch.setenv("GAUGE_JIG", "/nonexistent/jig")
    monkeypatch.setenv("PATH", "/usr/bin:/bin")
    got = jig.read(REPO)
    want = json.loads((REPO / "jig-status.json").read_text())["specs"]
    assert got["source"] == "frontmatter"
    assert common(got["specs"]) == common(want)


def test_slice_records_carry_spec_release_and_done_at(tmp_path, monkeypatch):
    monkeypatch.setenv("GAUGE_JIG", "/nonexistent/jig")
    repo = tmp_path / "r"
    shutil.copytree(REPO / "docs", repo / "docs")
    git(repo, "init", "-q")
    s1 = "docs/specs/007-cart/slice-01-items.md"
    write(repo, s1, "---\nstatus: ready\n---\n\n# 007-01\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "start", date="2026-11-01T10:00:00+00:00")
    write(repo, s1, "---\nstatus: done\n---\n\n# 007-01\n")
    git(repo, "commit", "-qam", "done", date="2026-11-05T10:00:00Z")
    write(repo, s1, "---\nstatus: ready\n---\n\n# 007-01 reopened\n")
    git(repo, "commit", "-qam", "reopen", date="2026-11-06T10:00:00+00:00")
    write(repo, s1, "---\nstatus: done\n---\n\n# 007-01 again\n")
    git(repo, "commit", "-qam", "done again", date="2026-11-07T10:00:00+00:00")
    got = {x["id"]: x for x in jig.read(repo)["slices"]}
    assert got["007-01"]["spec"] == "007" and got["007-01"]["release"] == "checkout-v2"
    assert got["007-01"]["done_at"] == "2026-11-05T10:00:00Z"
    assert got["007-02"]["done_at"] is None and got["007-02"]["status"] == "ready"


def test_done_at_is_null_outside_git(tmp_path, monkeypatch):
    monkeypatch.setenv("GAUGE_JIG", "/nonexistent/jig")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    shutil.copytree(REPO / "docs", tmp_path / "p" / "docs")
    got = {x["id"]: x for x in jig.read(tmp_path / "p")["slices"]}
    assert got["007-01"]["status"] == "done" and got["007-01"]["done_at"] is None


def test_done_at_for_a_project_below_the_git_top_level(tmp_path, monkeypatch):
    monkeypatch.setenv("GAUGE_JIG", "/nonexistent/jig")
    top = tmp_path / "mono"
    git(tmp_path, "init", "-q", str(top))
    shutil.copytree(REPO / "docs", top / "apps" / "shop" / "docs")
    git(top, "add", "-A")
    git(top, "commit", "-qm", "add", date="2026-10-01T09:00:00Z")
    got = {x["id"]: x for x in jig.read(top / "apps" / "shop")["slices"]}
    assert got["007-01"]["done_at"] == "2026-10-01T09:00:00Z"


def test_jig_found_on_path(tmp_path, monkeypatch):
    payload = (REPO / "jig-status.json").read_text()
    fake = fake_jig(tmp_path, payload)
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "jig").symlink_to(fake)
    monkeypatch.delenv("GAUGE_JIG", raising=False)
    monkeypatch.setenv("PATH", f"{tmp_path / 'bin'}:/usr/bin:/bin")
    assert jig.read(REPO)["source"] == "jig status --json"


def test_malformed_v1_payload_falls_back(tmp_path, monkeypatch):
    for bad in ('{"version": 1, "specs": "x"}', '{"version": 1, "specs": [1]}',
                '{"version": 1, "specs": [{"id": "007-a", "slices": [2]}]}'):
        monkeypatch.setenv("GAUGE_JIG", fake_jig(tmp_path, bad))
        got = jig.read(REPO)
        assert got["source"] == "frontmatter" and got["warnings"], bad


def test_frontmatter_needs_an_exact_closing_line(tmp_path, monkeypatch):
    monkeypatch.setenv("GAUGE_JIG", "/nonexistent/jig")
    write(tmp_path, "docs/specs/010-x/spec.md", "---\nstatus: ready\n----\nbody\n")
    write(tmp_path, "docs/specs/010-x/slice-01-a.md", "---\nstatus: done\n---\n")
    got = jig.read(tmp_path)
    assert got["specs"][0]["status"] == "?"
    assert got["slices"][0]["status"] == "done"


def test_trailers_map_commits_to_slices_and_reviews(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    git(repo, "init", "-q")
    write(repo, "a.txt", "1")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "feat: a\n\nJig-Spec: 007-01, 007-02\nJig-Review: pass "
        "tree:abc reviewer covers:007-01,007-02")
    write(repo, "a.txt", "2")
    git(repo, "commit", "-qam", "fix: b\n\nJig-Bug: 003")
    write(repo, "a.txt", "3")
    git(repo, "commit", "-qam", "chore: nothing")
    write(repo, "a.txt", "4")
    git(repo, "commit", "-qam", "docs: quote\n\nCommits name their slice with a line like\n"
        "Jig-Spec: 999-01\nin the trailer block.\n\nSigned-off-by: x <x@example.com>")
    write(repo, "a.txt", "5")
    git(repo, "commit", "-qam", "feat: split\n\nBody.\n\nJig-Spec: 007-03\n\n"
        "Co-Authored-By: x <x@example.com>\nJig-Review: pass tree:t r\n  covers:007-03")
    write(repo, "sub/b.txt", "1")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "feat: sub\n\nJig-Spec: 008-01")
    assert list(jig.trailers(repo / "sub").values())[0]["slices"] == ["008-01"]
    assert len(jig.trailers(repo / "sub")) == 1
    t = jig.trailers(repo)
    assert "999-01" not in [s for v in t.values() for s in v["slices"]]
    split = next(v for v in t.values() if v["slices"] == ["007-03"])
    assert split["reviews"] == [{"verdict": "pass", "covers": ["007-03"]}]
    t = {k: v for k, v in t.items() if v["slices"] not in (["008-01"], ["007-03"])}
    assert len(t) == 2
    first = next(v for v in t.values() if v["slices"])
    assert first["slices"] == ["007-01", "007-02"]
    assert first["reviews"] == [{"verdict": "pass", "covers": ["007-01", "007-02"]}]
    bug = next(v for v in t.values() if not v["slices"])
    assert bug["bugs"] == ["003"]
    assert jig.trailers(tmp_path / "nogit") == {}


def test_unsafe_release_slug_is_never_joined(tmp_path, monkeypatch):
    monkeypatch.setenv("GAUGE_JIG", "/nonexistent/jig")
    write(tmp_path, "docs/specs/009-x/spec.md", "---\nstatus: draft\nrelease: ../../etc\n---\n")
    write(tmp_path, "docs/specs/009-x/slice-01-a.md", "---\nstatus: draft\n---\n")
    got = jig.read(tmp_path)
    assert got["specs"][0]["release"] is None
    assert got["slices"][0]["release"] is None
    assert any("009" in w and "release" in w for w in got["warnings"])


def test_unsafe_slug_from_jig_status_too(tmp_path, monkeypatch):
    payload = {"version": 1, "specs": [
        {"id": "009-x", "path": "docs/specs/009-x/spec.md", "status": "draft",
         "release": "a/b", "slices": []},
        {"id": "010-y", "path": "docs/specs/010-y/spec.md", "status": "draft",
         "release": 5, "slices": []},
        {"id": "011-z", "path": "docs/specs/011-z/spec.md", "status": "draft",
         "release": "checkout-v2\n", "slices": []}]}
    (tmp_path / "docs/specs").mkdir(parents=True)
    monkeypatch.setenv("GAUGE_JIG", fake_jig(tmp_path, json.dumps(payload)))
    got = jig.read(tmp_path)
    assert [s["release"] for s in got["specs"]] == [None, None, None]
    assert len(got["warnings"]) == 3


def test_no_specs_folder_is_empty_and_changes_nothing(tmp_path, monkeypatch):
    monkeypatch.setenv("GAUGE_JIG", "/nonexistent/jig")
    git(tmp_path, "init", "-q")
    write(tmp_path, "README.md", "x")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-qm", "init")
    before = git(tmp_path, "status", "--porcelain")
    got = jig.read(tmp_path)
    assert got["specs"] == [] and got["slices"] == [] and got["warnings"] == []
    assert git(tmp_path, "status", "--porcelain") == before


def test_trailers_match_real_jig_commit_shapes():
    msg = ("feat(x): y\n\nProse mentioning\nJig-Spec: 999-01 inline.\n\nJig-Spec: 018-02\n\n"
           "Co-Authored-By: A <a@example.com>\nClaude-Session: https://example.invalid/s\n"
           "Jig-Review: pass tree:abc fresh covers:018-02")
    assert jig.closing_trailers(msg) == [
        "Jig-Spec: 018-02", "Co-Authored-By: A <a@example.com>",
        "Claude-Session: https://example.invalid/s",
        "Jig-Review: pass tree:abc fresh covers:018-02"]
    assert jig.closing_trailers("Jig-Spec: 001-01") == []


def test_commit_times_are_utc_z_whatever_the_zone(tmp_path, monkeypatch):
    """B-done-at-timestamp-format: git prints %cI as +00:00 or Z by version, and keeps a
    commit's own offset; gauge reports UTC with Z."""
    monkeypatch.setenv("GAUGE_JIG", "/nonexistent/jig")
    repo = tmp_path / "r"
    shutil.copytree(REPO / "docs", repo / "docs")
    git(repo, "init", "-q")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "add\n\nJig-Spec: 007-01", date="2026-10-01T11:30:00+02:00")
    got = {x["id"]: x for x in jig.read(repo)["slices"]}
    assert got["007-01"]["done_at"] == "2026-10-01T09:30:00Z"
    [entry] = jig.trailers(repo).values()
    assert entry["at"] == "2026-10-01T09:30:00Z"

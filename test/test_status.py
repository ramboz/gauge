"""Slice 020-04: `gauge status` output."""

import json
import shutil
from datetime import date

import pytest
from conftest import FIXTURES, ROOT, fixture_setup, write

from gauge import cli, status

TODAY = date(2026, 12, 18)


def run(capsys, *argv):
    code = cli.main(["status", "--today", TODAY.isoformat(), *argv])
    out = capsys.readouterr()
    return code, out.out, out.err


@pytest.fixture
def scenario(tmp_path, monkeypatch):
    return fixture_setup(tmp_path, monkeypatch)


def report(capsys, *argv):
    code, out, err = run(capsys, "--json", *argv)
    assert code == 0, err
    return json.loads(out)


def test_releases_with_progress_forecast_rag_and_spend(scenario, capsys):
    got = report(capsys)
    assert got["v"] == 1 and set(got) == {"v", "projects", "attention", "warnings"}
    [p] = got["projects"]
    rel = {r["slug"]: r for r in p["releases"]}
    v2 = rel["checkout-v2"]
    assert (v2["title"], v2["status"], v2["plan"]) == ("Checkout v2", "committed", True)
    assert {k: v2["progress"][k] for k in ("done", "total", "pct")} == {
        "done": 1, "total": 2, "pct": 50}
    assert v2["progress"]["scope_change"] in (0, None)  # one commit of fixture history
    assert rel["no-such-plan"]["progress"]["scope_change"] is None
    assert (v2["forecast"], v2["reason"], v2["rag"]) == ("unknown", "insufficient-history",
                                                         "gray")
    assert v2["spend"] == {"claude": {"unit": "usd", "amount": 1.5},
                           "copilot": {"unit": "credits", "amount": 5.0}}
    orphan = rel["no-such-plan"]
    assert (orphan["plan"], orphan["status"], orphan["progress"]["total"]) == (False,
                                                                               "unknown", 0)
    assert p["spend"]["codex"] == {"unit": "tokens", "amount": 9000.0}


def test_attention_lists_open_releases_with_reasons(scenario, capsys):
    got = report(capsys)
    assert [(a["release"], a["tier"]) for a in got["attention"]] == [
        ("no-such-plan", 3), ("checkout-v2", 4)]
    assert got["attention"][0]["reasons"][0]["source"] == "shaper"


def test_status_spend_equals_gauge_spend_by_project_release(scenario, capsys):
    st = report(capsys)
    assert cli.main(["spend", "--by", "project,release", "--json"]) == 0
    sp = json.loads(capsys.readouterr().out)
    from_spend = {}
    for host, sec in sp["hosts"].items():
        for g in sec["groups"]:
            key = (g["key"]["project"], g["key"]["release"])
            from_spend.setdefault(key, {})[host] = g["amount"]
    from_status = {}
    for p in st["projects"]:
        for r in p["releases"]:
            for host, cell in (r["spend"] or {}).items():
                from_status.setdefault((p["id"], r["slug"]), {})[host] = cell["amount"]
    shared = {k: v for k, v in from_spend.items() if k[1] != "unattributed"}
    assert from_status == shared


def test_a_project_without_plans(tmp_path, monkeypatch, capsys):
    fixture_setup(tmp_path, monkeypatch)
    bare = tmp_path / "bare"
    write(bare, "docs/specs/001-a/spec.md", "---\nstatus: ready\n---\n")
    write(bare, "docs/specs/001-a/slice-01-x.md", "---\nstatus: done\n---\n")
    reg = json.loads(open(tmp_path / "config.json").read())
    reg["projects"].append({"id": "acme/bare", "path": str(bare)})
    write(tmp_path, "config.json", json.dumps(reg))
    got = report(capsys, "--project", "acme/bare")
    [p] = got["projects"]
    assert (p["specs"], p["slices"], p["releases"]) == (1, 1, [])
    assert p["forecast"] == {"forecast": "unknown", "reason": "no-release-plan", "rag": "gray"}
    assert p["spend"] == {}
    out = run(capsys, "--project", "acme/bare")[1]
    assert "forecast: unknown (no-release-plan)" in out


def test_markdown_is_the_default(scenario, capsys):
    code, out, _ = run(capsys)
    assert code == 0
    assert "| release | title | status | progress | forecast | RAG | spend |" in out
    assert ("| checkout-v2 | Checkout v2 | committed | 1/2 (50%) | unknown "
            "(insufficient-history) | gray | claude $1.50 · copilot 5.0 credits |") in out
    assert "## Attention" in out
    assert "1. tier 3 · acme/shop · no-such-plan: shaper:" in out


def test_spend_failure_still_prints_releases_and_exits_0(scenario, capsys, tmp_path,
                                                         monkeypatch):
    monkeypatch.setenv("GAUGE_COST_PY", str(tmp_path / "absent.py"))
    got = report(capsys)
    [p] = got["projects"]
    assert p["spend"] is None and all(r["spend"] is None for r in p["releases"])
    assert any("spend shown as unknown" in w for w in got["warnings"])
    assert "| unknown |" in run(capsys)[1]


def test_registry_errors_exit_2(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("GAUGE_CONFIG", str(tmp_path / "absent.json"))
    code, out, err = run(capsys)
    assert code == 2 and out == ""


def test_readme_documents_status_json():
    text = (ROOT / "README.md").read_text()
    for needle in ("gauge status", '"attention"', '"releases"', '"forecast"', '"rag"'):
        assert needle in text, needle


def test_newest_review_wins():
    trailers = {"new": {"reviews": [{"verdict": "fail", "covers": ["001-01"]}]},
                "old": {"reviews": [{"verdict": "pass", "covers": ["001-01", "001-02"]}]}}
    assert status._newest_reviews(trailers) == {"001-01": "fail", "001-02": "pass"}


def test_closed_releases_stay_out_of_the_attention_queue(tmp_path, monkeypatch, capsys):
    fixture_setup(tmp_path, monkeypatch)
    proj = tmp_path / "proj"
    for slug, state in (("old", "shipped"), ("gone", "dropped"), ("live", "candidate")):
        write(proj, f"docs/releases/{slug}.md",
              f"# Release Plan: {slug}\n\n## Status\n\n`{state}`\n")
    reg = json.loads(open(tmp_path / "config.json").read())
    reg["projects"].append({"id": "acme/proj", "path": str(proj)})
    write(tmp_path, "config.json", json.dumps(reg))
    got = report(capsys, "--project", "acme/proj")
    assert {r["slug"]: r["forecast"] for r in got["projects"][0]["releases"]} == {
        "gone": "closed", "live": "unknown", "old": "closed"}
    assert [a["release"] for a in got["attention"]] == ["live"]


def test_unpriced_sessions_show_per_project_and_warnings_are_prefixed_once(scenario, capsys):
    got = report(capsys)
    [p] = got["projects"]
    assert p["not_yet_priced"] == {"claude": 1}
    assert len(got["warnings"]) == len(set(got["warnings"]))
    assert all(w.startswith(("acme/shop: ", "jig:", "spend:")) for w in got["warnings"])
    assert "sessions not yet priced: claude 1" in run(capsys)[1]


def test_an_unknown_project_is_warned_about(scenario, capsys):
    got = report(capsys, "--project", "nobody/here")
    assert got["projects"] == [] and got["warnings"] == [
        "status: project nobody/here is not in the registry"]


def test_scope_change_is_shown_next_to_progress(monkeypatch):
    rep = {"projects": [{"id": "a/b", "spend": {}, "not_yet_priced": {}, "releases": [
        {"slug": "r", "title": "R", "status": "committed", "plan": True,
         "progress": {"done": 37, "total": 45, "pct": 82, "scope_change": 9},
         "forecast": "advancing", "reason": None, "rag": "gray", "spend": {}},
        {"slug": "q", "title": "Q", "status": "committed", "plan": True,
         "progress": {"done": 1, "total": 2, "pct": 50, "scope_change": 0},
         "forecast": "advancing", "reason": None, "rag": "gray", "spend": {}}]}],
           "attention": [], "warnings": []}
    out = status.markdown(rep)
    assert "| 37/45 (82%), scope +9 |" in out
    assert "| 1/2 (50%) |" in out


def test_a_capped_run_reaches_attention_through_its_launched_pass(tmp_path, monkeypatch,
                                                                  capsys):
    fixture_setup(tmp_path, monkeypatch)
    ledger = write(tmp_path, "ledger.jsonl", "".join(json.dumps(e) + "\n" for e in [
        {"kind": "launch", "run_id": "a1b2c3d4e5f6", "goal": "not-a-slice", "host": "claude",
         "unit": "usd", "reserved": 2},
        {"kind": "observe", "run_id": "a1b2c3d4e5f6", "session_id": "x", "decision": "cap"}]))
    monkeypatch.setenv("SERVO_LEDGER", str(ledger))
    got = report(capsys)
    v2 = next(a for a in got["attention"] if a["release"] == "checkout-v2")
    assert v2["tier"] == 2 and v2["reasons"][0] == {
        "source": "servo", "reason": "run on 007-02 ended in cap"}


def test_a_started_pass_ties_a_capped_run_to_its_slice_once(tmp_path, monkeypatch, capsys):
    """018-07 AC 7: started only, started then launched, and launched only all agree."""
    fixture_setup(tmp_path, monkeypatch)
    ledger = write(tmp_path, "ledger.jsonl", "".join(json.dumps(e) + "\n" for e in [
        {"kind": "launch", "run_id": "r1", "goal": "not-a-slice", "host": "claude",
         "unit": "usd", "reserved": 2},
        {"kind": "observe", "run_id": "r1", "session_id": "x", "decision": "cap"}]))
    monkeypatch.setenv("SERVO_LEDGER", str(ledger))
    repo = tmp_path / "shop"
    shutil.copytree(FIXTURES / "repo", repo)
    write(tmp_path, "config.json", json.dumps(
        {"version": 1, "projects": [{"id": "acme/shop", "path": str(repo)}]}))
    started = {"slice": "007-02", "outcome": "started", "run_id": "r1"}
    launched = dict(started, outcome="launched")
    for rows in ([started], [started, launched], [launched]):
        write(repo, ".hopper/passes.jsonl", "".join(json.dumps(r) + "\n" for r in rows))
        v2 = next(a for a in report(capsys)["attention"] if a["release"] == "checkout-v2")
        assert (v2["tier"], v2["reasons"]) == (2, [
            {"source": "servo", "reason": "run on 007-02 ended in cap"}]), rows


@pytest.mark.parametrize("command", ["spend", "status"])
@pytest.mark.parametrize("form", ["--json", "--md"])
def test_publish_and_pr_show_in_no_report(scenario, capsys, command, form):
    """018-07 AC 8: the fixture's launched pass carries both fields."""
    assert '"publish":"draft-opened"' in (FIXTURES / "repo/.hopper/passes.jsonl").read_text()
    assert cli.main([command, form]) == 0
    out = capsys.readouterr().out
    assert out.strip()
    for leak in ("publish", "draft-opened", "shop/pull/12", '"pr"'):
        assert leak not in out, leak

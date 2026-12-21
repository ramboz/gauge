"""Slice 019-02: `gauge spend` rollup and output."""

import json
import os

import pytest
from conftest import FIXTURES, ROOT, fixture_setup

from gauge import cli, rollup, spend


def run(capsys, *argv):
    code = cli.main(["spend", *argv])
    out = capsys.readouterr()
    return code, out.out, out.err


@pytest.fixture
def scenario(tmp_path, monkeypatch):
    return fixture_setup(tmp_path, monkeypatch)


def groups(report, host):
    return {tuple(g["key"].values()): g for g in report["hosts"][host]["groups"]}


def test_fixture_by_release_and_slice(scenario, capsys):
    code, out, _ = run(capsys, "--by", "release,slice", "--json")
    assert code == 0
    report = json.loads(out)
    assert report["v"] == 1 and report["by"] == ["release", "slice"]
    claude = groups(report, "claude")
    assert claude[("checkout-v2", "007-02")]["amount"] == 1.2
    assert claude[("checkout-v2", "007-01")]["amount"] == 0.3
    assert groups(report, "copilot") == {("checkout-v2", "007-01"): {
        "key": {"release": "checkout-v2", "slice": "007-01"}, "amount": 5.0, "share": 1.0,
        "calls": 2, "sessions": 1}}
    assert groups(report, "codex")[("unattributed", "unattributed")]["amount"] == 9000.0


def test_default_dims_units_per_host_and_counts(scenario, capsys):
    report = json.loads(run(capsys, "--json")[1])
    assert report["by"] == ["project", "activity"]
    hosts = report["hosts"]
    assert [(h, hosts[h]["unit"], hosts[h]["total"]) for h in rollup.HOSTS] == [
        ("claude", "usd", 1.5), ("copilot", "credits", 5.0), ("codex", "tokens", 9000.0)]
    impl = groups(report, "claude")[("acme/shop", "implement")]
    assert (impl["calls"], impl["sessions"], impl["share"]) == (3, 1, 0.8)


def test_evidence_shares_and_not_yet_priced(scenario, capsys):
    claude = json.loads(run(capsys, "--json")[1])["hosts"]["claude"]
    assert claude["item_sources"] == {"tag": 0.8, "request": 0.2}
    assert claude["activity_sources"] == {"tag": 0.8, "subagent": 0.15, "guess": 0.05}
    assert claude["not_yet_priced"] == 1


def test_markdown_is_the_default(scenario, capsys):
    code, out, _ = run(capsys, "--by", "release,slice")
    assert code == 0
    assert "## Claude Code: $1.50 (2 session(s); 1 session(s) not yet priced)" in out
    assert "| release | slice | amount | share | calls | sessions |" in out
    assert "| checkout-v2 | 007-02 | $1.20 | 80.0% | 3 | 1 |" in out
    assert "| unattributed | unattributed | 9,000 tokens | 100.0% | 1 | 1 |" in out
    assert "Spec/slice evidence: tag 80.0%, request 20.0%." in out
    assert "## Copilot CLI: 5.0 credits" in out


def test_unknown_dimension_exits_2_naming_it(scenario, capsys):
    code, _, err = run(capsys, "--by", "release,colour")
    assert code == 2 and "colour" in err


def test_no_spend_in_range(tmp_path, monkeypatch, capsys):
    fixture_setup(tmp_path, monkeypatch, [])
    code, out, _ = run(capsys)
    assert code == 0
    assert out.count("no spend found") == 3
    report = json.loads(run(capsys, "--json")[1])
    assert all(report["hosts"][h]["total"] is None for h in rollup.HOSTS)


def test_cost_failure_exits_2(tmp_path, monkeypatch, capsys):
    fixture_setup(tmp_path, monkeypatch)
    monkeypatch.setenv("GAUGE_COST_PY", str(tmp_path / "absent.py"))
    code, out, err = run(capsys)
    assert code == 2 and out == "" and "GAUGE_COST_PY" in err


def test_project_filter_covers_not_yet_priced(scenario, capsys):
    report = json.loads(run(capsys, "--project", "other/repo", "--json")[1])
    assert all(report["hosts"][h]["total"] is None for h in rollup.HOSTS)
    assert "spend: project other/repo is not in the registry" in report["warnings"]
    assert all(report["hosts"][h]["not_yet_priced"] == 0 for h in rollup.HOSTS)
    report = json.loads(run(capsys, "--project", "acme/shop", "--json")[1])
    assert report["hosts"]["claude"]["not_yet_priced"] == 1
    assert report["hosts"]["claude"]["total"] == 1.5


def test_host_and_since_reach_cost_py_and_only_that_host_is_shown(scenario, capsys,
                                                                  tmp_path):
    script = os.environ["GAUGE_COST_PY"]
    log = tmp_path / "argv.txt"
    with open(script, "a") as f:
        f.write(f"open({str(log)!r}, 'w').write(' '.join(sys.argv[1:]))\n")
    report = json.loads(run(capsys, "--host", "claude", "--since", "2026-12-01",
                            "--json")[1])
    assert log.read_text().startswith("--records --since 2026-12-01 --host claude --cache ")
    assert list(report["hosts"]) == ["claude"]
    with pytest.raises(SystemExit):
        cli.main(["spend", "--host", "gemini"])


def test_explicit_md_and_warnings_are_shown(scenario, capsys):
    code, out, _ = run(capsys, "--md")
    assert code == 0 and "## Claude Code" in out
    report = json.loads(run(capsys, "--json")[1])
    assert report["warnings"]
    for w in report["warnings"]:
        assert f"- {w}" in out


def test_pending_counts_distinct_sessions():
    unpriced = [{"host": "claude", "session": "a", "project": "x/y"},
                {"host": "claude", "session": "a", "project": "x/y"},
                {"host": "codex", "session": "b", "project": None}]
    assert spend.pending(unpriced) == {"claude": ["a"], "codex": ["b"]}
    assert spend.pending(unpriced, "x/y") == {"claude": ["a"]}


def test_cross_unit_records_are_never_summed():
    recs = [{"host": "claude", "unit": "usd", "amount": 1, "session": "a"},
            {"host": "claude", "unit": "tokens", "amount": 1, "session": "b"}]
    with pytest.raises(rollup.MixedUnits):
        rollup.rollup(recs, {}, ["host"])


def test_main_agent_groups_as_main_not_unattributed(scenario, capsys):
    report = json.loads(run(capsys, "--by", "agent", "--json")[1])
    assert set(groups(report, "claude")) == {("main",), ("jig:reviewer",)}


def test_readme_documents_the_json_shape():
    text = (ROOT / "README.md").read_text()
    for needle in ('"hosts"', '"groups"', '"item_sources"', '"not_yet_priced"',
                   "gauge spend"):
        assert needle in text, needle


def test_a_remainder_with_no_agent_is_unattributed_not_main(tmp_path, monkeypatch, capsys):
    rec = json.loads((FIXTURES / "cost-records.jsonl").read_text().split("\n")[0])
    rem = dict(rec, priced="remainder", agent=None, amount=0.5, session="r1")
    fixture_setup(tmp_path, monkeypatch, [rec, rem])
    report = json.loads(run(capsys, "--by", "agent", "--json")[1])
    assert {k: g["amount"] for k, g in groups(report, "claude").items()} == {
        ("main",): rec["amount"], ("unattributed",): 0.5}


def test_a_failing_cost_py_exits_2_through_the_command(tmp_path, monkeypatch, capsys):
    fixture_setup(tmp_path, monkeypatch)
    bad = tmp_path / "bad.py"
    bad.write_text("import sys\nsys.stderr.write('boom\\n')\nsys.exit(3)\n")
    monkeypatch.setenv("GAUGE_COST_PY", str(bad))
    code, out, err = run(capsys)
    assert code == 2 and out == "" and "boom" in err


def test_mixed_units_exit_2_through_the_command(tmp_path, monkeypatch, capsys):
    rec = json.loads((FIXTURES / "cost-records.jsonl").read_text().split("\n")[0])
    fixture_setup(tmp_path, monkeypatch, [rec, dict(rec, unit="tokens", session="z")])
    code, out, err = run(capsys)
    assert code == 2 and out == "" and "mix units" in err


def test_pipes_in_values_are_escaped_in_markdown(tmp_path, monkeypatch, capsys):
    rec = json.loads((FIXTURES / "cost-records.jsonl").read_text().split("\n")[0])
    fixture_setup(tmp_path, monkeypatch, [dict(rec, model="a|b")])
    out = run(capsys, "--by", "model")[1]
    assert "| a\\|b | $" in out

"""Slice 018-06: host spend through jig's cost.py."""

import hashlib
import json
import os
import sys
from collections import defaultdict

import pytest
from conftest import FIXTURES, ROOT, write

from gauge import cost

RECORDS = FIXTURES / "cost-records.jsonl"
CONFIGURED = os.environ.get("GAUGE_COST_PY")


def fake_cost_py(tmp_path, body=None, code=0):
    """A stand-in cost.py: logs its argv, prints `body` (default: the fixture records)."""
    log = tmp_path / "argv.json"
    text = RECORDS.read_text() if body is None else body
    out = write(tmp_path, "data.jsonl", text)
    script = write(tmp_path, "cost.py", (
        "import json, sys\n"
        f"open({str(log)!r}, 'w').write(json.dumps(sys.argv[1:]))\n"
        f"sys.stdout.write(open({str(out)!r}).read())\n"
        f"sys.exit({code})\n"))
    return script, log


def totals(records):
    out = defaultdict(float)
    for r in records:
        out[(r["host"], r["unit"])] += r["amount"]
    return {k: round(v, 6) for k, v in out.items()}


def test_runs_with_records_and_passes_filters_through(tmp_path, monkeypatch):
    script, log = fake_cost_py(tmp_path)
    monkeypatch.setenv("GAUGE_COST_PY", str(script))
    cost.run(since="2026-12-01", host="claude")
    assert json.loads(log.read_text())[:5] == ["--records", "--since", "2026-12-01",
                                               "--host", "claude"]


def test_keeps_parsed_logs_in_gauge_own_cache_folder(tmp_path, monkeypatch):
    """Bug 005: cost.py re-read every host's whole history on each run. Its `--cache`
    (jig spec 155) keeps each log's parsed result, in gauge's own cache folder."""
    script, log = fake_cost_py(tmp_path)
    monkeypatch.setenv("GAUGE_COST_PY", str(script))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
    got = cost.run()
    argv = json.loads(log.read_text())
    assert "--cache" in argv, argv
    assert argv[argv.index("--cache") + 1] == str(tmp_path / "xdg" / "gauge" / "cost-cache")
    assert len(got["records"]) == 8 and got["warnings"] == []


def test_a_cost_py_without_cache_runs_again_without_it(tmp_path, monkeypatch):
    """A $GAUGE_COST_PY older than jig spec 155 rejects `--cache`: its records still come
    through, read the slow way, and nothing is reported as failed."""
    data = write(tmp_path, "data.jsonl", RECORDS.read_text())
    calls = tmp_path / "calls.txt"
    script = write(tmp_path, "cost.py", (
        "import argparse, sys\n"
        f"open({str(calls)!r}, 'a').write(' '.join(sys.argv[1:]) + '\\n')\n"
        "p = argparse.ArgumentParser(prog='cost.py')\n"
        "p.add_argument('--records', action='store_true')\n"
        "p.add_argument('--since')\n"
        "p.add_argument('--host')\n"
        "p.parse_args()\n"
        f"sys.stdout.write(open({str(data)!r}).read())\n"))
    monkeypatch.setenv("GAUGE_COST_PY", str(script))
    got = cost.run(host="codex")
    runs = calls.read_text().splitlines()
    assert len(runs) == 2 and "--cache" in runs[0] and runs[1] == "--records --host codex"
    assert len(got["records"]) == 8 and got["warnings"] == []


def test_fixture_totals_and_not_yet_priced(tmp_path, monkeypatch):
    script, _ = fake_cost_py(tmp_path)
    monkeypatch.setenv("GAUGE_COST_PY", str(script))
    got = cost.run()
    assert totals(got["records"]) == {("claude", "usd"): 1.5, ("copilot", "credits"): 5.0,
                                      ("codex", "tokens"): 9000.0}
    assert got["not_yet_priced"] == {"claude": ["c-live-0003"]}
    assert "c-live-0003" not in {r["session"] for r in got["records"]}
    assert got["warnings"] == []


def test_invalid_records_are_dropped_and_counted(tmp_path, monkeypatch):
    good = json.loads(RECORDS.read_text().split("\n")[0])
    bad = [dict(good, unit="eur"), dict(good, amount=-1), dict(good, amount=True),
           {k: v for k, v in good.items() if k != "session"}, dict(good, item_source="x"),
           dict(good, spec=7)]
    body = "".join(json.dumps(r) + "\n" for r in [good, *bad]) + "not json\n"
    script, _ = fake_cost_py(tmp_path, body)
    monkeypatch.setenv("GAUGE_COST_PY", str(script))
    got = cost.run()
    assert len(got["records"]) == 1
    assert got["warnings"] == ["spend: dropped 7 record(s) that are not spend-record v1"]


@pytest.mark.parametrize("body,code,needle", [
    ("", 2, "failed"),
    ('{"v": 2, "kind": "spend"}\n', 0, "version 2"),
])
def test_failures_raise_naming_the_pin(tmp_path, monkeypatch, body, code, needle):
    script, _ = fake_cost_py(tmp_path, body, code)
    monkeypatch.setenv("GAUGE_COST_PY", str(script))
    with pytest.raises(cost.CostError, match=needle) as err:
        cost.run()
    assert cost.PIN["commit"][:12] in str(err.value)


def test_missing_configured_path_raises(tmp_path, monkeypatch):
    monkeypatch.setenv("GAUGE_COST_PY", str(tmp_path / "absent.py"))
    with pytest.raises(cost.CostError, match="GAUGE_COST_PY"):
        cost.run()


class FakeResponse:
    def __init__(self, data):
        self.data = data

    def read(self):
        return self.data

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_fetches_the_pinned_copy_once_and_checks_its_hash(tmp_path, monkeypatch):
    monkeypatch.delenv("GAUGE_COST_PY", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    data = b"print('fake')\n"
    calls = []

    def urlopen(url, timeout):
        calls.append(url)
        return FakeResponse(data)

    monkeypatch.setattr(cost.urllib.request, "urlopen", urlopen)
    monkeypatch.setitem(cost.PIN, "sha256", hashlib.sha256(data).hexdigest())
    first = cost.locate()
    assert first.read_bytes() == data and str(tmp_path / "cache") in str(first)
    assert calls == [f"https://raw.githubusercontent.com/ramboz/jig/{cost.PIN['commit']}/"
                     "v3/tools/cost.py"]
    assert cost.locate() == first and len(calls) == 1
    assert ROOT not in first.parents


def test_refuses_a_fetched_copy_with_the_wrong_hash(tmp_path, monkeypatch):
    monkeypatch.delenv("GAUGE_COST_PY", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    monkeypatch.setattr(cost.urllib.request, "urlopen",
                        lambda url, timeout: FakeResponse(b"tampered"))
    with pytest.raises(cost.CostError, match="SHA-256"):
        cost.locate()
    assert not (cost.cache_dir() / "cost.py").exists()


def test_offline_fetch_raises(tmp_path, monkeypatch):
    monkeypatch.delenv("GAUGE_COST_PY", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))

    def urlopen(url, timeout):
        raise OSError("offline")

    monkeypatch.setattr(cost.urllib.request, "urlopen", urlopen)
    with pytest.raises(cost.CostError, match="GAUGE_COST_PY"):
        cost.locate()


def test_checker_matches_the_schema():
    schema = json.loads((ROOT / "schemas/spend-record-v1.schema.json").read_text())
    assert set(cost.REQUIRED) == set(schema["required"])
    for key, allowed in cost.ENUMS.items():
        assert list(allowed) == schema["properties"][key]["enum"], key


@pytest.mark.parametrize("task,activity", [
    ("spec", "spec"), ("architecture", "architecture"), ("decide", "architecture"),
    ("implement", "implement"), ("build", "implement"), ("review", "review"),
    ("research", "research"), ("debug", "fix"), ("fix", "fix"),
    ("coordinate", "dispatch"), ("docs", "other"), ("ship", "other"),
    ("compaction", "other"), ("weird", "other"),
])
def test_task_words_map_to_activities_when_cost_py_leaves_none(task, activity):
    rec = {"activity": None, "activity_source": "agent", "task": task, "tags": {}}
    got = cost.normalize(rec)
    assert got["activity"] == activity and got["source_task"] == task
    assert got["activity_source"] == "subagent"
    if task in ("docs", "ship", "compaction", "weird"):
        assert got["tags"]["task"] == task


def test_a_mapped_activity_from_cost_py_is_kept():
    rec = {"activity": "review", "activity_source": "tag", "task": "review", "tags": {}}
    assert cost.normalize(rec)["activity"] == "review"


@pytest.mark.skipif(not CONFIGURED, reason="no jig checkout configured (GAUGE_COST_PY)")
def test_real_cost_py_on_the_fixture_logs(monkeypatch):
    for var, sub in (("CLAUDE_CONFIG_DIR", "claude"), ("COPILOT_HOME", "copilot"),
                     ("CODEX_HOME", "codex")):
        monkeypatch.setenv(var, str(FIXTURES / sub))
    got = cost.run()
    assert totals(got["records"]) == {("claude", "usd"): 1.5, ("copilot", "credits"): 5.0,
                                      ("codex", "tokens"): 9000.0}
    assert got["not_yet_priced"] == {"claude": ["c-live-0003"]}
    assert sys.executable


def test_a_line_without_a_version_is_dropped_not_fatal(tmp_path, monkeypatch):
    good = RECORDS.read_text().split("\n")[0]
    script, _ = fake_cost_py(tmp_path, good + "\n" + '{"kind": "spend"}\n')
    monkeypatch.setenv("GAUGE_COST_PY", str(script))
    got = cost.run()
    assert len(got["records"]) == 1
    assert got["warnings"] == ["spend: dropped 1 record(s) that are not spend-record v1"]

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "test" / "fixtures" / "pegboard"
# Real tools only when the run configures them (the opt-in real-tool tests).
CONFIGURED_COST_PY = os.environ.get("GAUGE_COST_PY")


@pytest.fixture(autouse=True)
def isolated(tmp_path_factory, monkeypatch):
    """Bug 004: no test reads the developer's real host logs, writes to their home or
    cache, or reaches the network, even through a `gauge` subprocess."""
    base = tmp_path_factory.mktemp("gauge-isolated")
    for var in ("CLAUDE_CONFIG_DIR", "COPILOT_HOME", "CODEX_HOME", "XDG_CACHE_HOME", "HOME"):
        folder = base / var.lower()
        folder.mkdir()
        monkeypatch.setenv(var, str(folder))
    stub = base / "stub-cost.py"
    stub.write_text("")  # prints no records
    monkeypatch.setenv("GAUGE_COST_PY", CONFIGURED_COST_PY or str(stub))
    for var in ("HTTPS_PROXY", "https_proxy", "HTTP_PROXY", "http_proxy"):
        monkeypatch.setenv(var, "http://127.0.0.1:9")
    monkeypatch.delenv("NO_PROXY", raising=False)
    monkeypatch.delenv("no_proxy", raising=False)

    def blocked(*args, **kwargs):
        raise OSError("network fetches are blocked in tests")

    from gauge import cost
    monkeypatch.setattr(cost.urllib.request, "urlopen", blocked)


def run_gauge(*args, env=None, cwd=None):
    """Run the CLI as a user would: `python -m gauge …` from the repo root."""
    e = dict(os.environ)
    e["PYTHONPATH"] = str(ROOT) + os.pathsep + e.get("PYTHONPATH", "")
    e.update(env or {})
    return subprocess.run([sys.executable, "-m", "gauge", *args], cwd=cwd or ROOT, env=e,
                          capture_output=True, text=True)


GIT_ENV = {
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
    "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
}


def git(cwd, *args, date=None):
    e = dict(os.environ, **GIT_ENV)
    if date:
        e["GIT_AUTHOR_DATE"] = e["GIT_COMMITTER_DATE"] = date
    return subprocess.run(["git", *args], cwd=cwd, env=e, check=True, capture_output=True,
                          text=True).stdout


def write(root, rel, text):
    p = Path(root) / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p


def fixture_setup(tmp_path, monkeypatch, records=None):
    """Registry, servo ledger and a stand-in cost.py for the pegboard fixture scenario.

    The fixture's host logs ran in /w/shop; here that folder is the fixture repo, so the
    stand-in cost.py rewrites `cwd` to it."""
    import json as _json

    repo = FIXTURES / "repo"
    lines = (FIXTURES / "cost-records.jsonl").read_text().split("\n") if records is None \
        else [_json.dumps(r) for r in records]
    out = []
    for line in lines:
        if line.strip():
            rec = _json.loads(line)
            if rec.get("cwd") == "/w/shop":
                rec["cwd"] = str(repo)
            out.append(_json.dumps(rec))
    data = write(tmp_path, "records.jsonl", "\n".join(out) + "\n")
    script = write(tmp_path, "cost.py", "import sys\n"
                   f"sys.stdout.write(open({str(data)!r}).read())\n")
    reg = write(tmp_path, "config.json", _json.dumps(
        {"version": 1, "projects": [{"id": "acme/shop", "path": str(repo)}]}))
    monkeypatch.setenv("GAUGE_COST_PY", str(script))
    monkeypatch.setenv("GAUGE_CONFIG", str(reg))
    monkeypatch.setenv("SERVO_LEDGER", str(FIXTURES / "git-common/servo/ledger.jsonl"))
    monkeypatch.setenv("GAUGE_JIG", "/nonexistent/jig")
    return repo

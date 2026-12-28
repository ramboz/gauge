"""Slice 017-01: the Python skeleton replaces the Node runtime."""

import hashlib
import os
import re
import subprocess
import sys

from conftest import ROOT, run_gauge


def test_module_help_names_both_commands():
    out = run_gauge("--help")
    assert out.returncode == 0, out.stderr
    assert "{report,spend,status,statusline}" in out.stdout


def test_bin_entry_help():
    e = dict(os.environ)
    e.pop("PYTHONPATH", None)
    out = subprocess.run([sys.executable, str(ROOT / "bin" / "gauge"), "--help"],
                         cwd="/", env=e, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert "{report,spend,status,statusline}" in out.stdout


def test_both_commands_need_a_registry(tmp_path):
    # Built in 019-02 and 020-04. Without a registry they stop before reading any spend.
    for cmd in ("spend", "status"):
        out = run_gauge(cmd, env={"GAUGE_CONFIG": str(tmp_path / "absent.json")})
        assert out.returncode == 2, (cmd, out.stdout, out.stderr)
        assert "no project registry" in out.stderr


def test_pyproject_floor_and_no_runtime_deps():
    text = (ROOT / "pyproject.toml").read_text()
    assert re.search(r'^requires-python = ">=3\.9"$', text, re.M)
    assert not re.search(r"^dependencies\s*=", text, re.M)


GONE = ("src", "public", "package.json", "gauge.config.example.json", "oracle.sh",
        ".servo/design-eval")


def test_node_runtime_and_v2_tools_are_gone():
    for rel in GONE:
        assert not (ROOT / rel).exists(), rel
    assert not list(ROOT.glob("scripts/*.mjs"))
    assert not list((ROOT / "test").glob("*.test.mjs"))
    fixtures = sorted(p.name for p in (ROOT / "test" / "fixtures").iterdir())
    assert fixtures == ["pegboard"]


def digest(paths):
    h = hashlib.sha256()
    for p in sorted(paths):
        h.update(str(p.relative_to(ROOT)).encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()


# Recorded at the spec 017 base (daa4972); a slice that changes one re-pins it and says why.
KEPT = {
    "pegboard fixtures": (
        lambda: [p for p in (ROOT / "test/fixtures/pegboard").rglob("*") if p.is_file()],
        "PEGBOARD",
    ),
    "spend-record schema": (lambda: [ROOT / "schemas/spend-record-v1.schema.json"], "SCHEMA"),
    "closed ADRs 0001-0018": (
        lambda: [p for p in (ROOT / "docs/decisions").glob("adr-00*.md")
                 if int(p.name[4:8]) <= 18],
        "ADRS",
    ),
}
EXPECTED = {
    # re-pinned in 018-05 and 018-07 (hopper pass record) and 018-06 (cost.py records)
    "PEGBOARD": "f72ee294bc696458acbd709d3164e01d51771b5ae546e7b2a4719127b1497a90",
    "SCHEMA": "aa65a04f032d216c887c22e9c52446803a3f1f9531926132edf39e8b372df410",
    # re-pinned when paths from a computer, names of other projects and dead links were taken out
    "ADRS": "60a0a7de77cb8d1e3de5317a7bdf0a3eddfd83f79f618e36d77853e92b0d433e",
}


def test_kept_files_are_byte_identical():
    for name, (files, key) in KEPT.items():
        found = files()
        assert found, name
        assert digest(found) == EXPECTED[key], name


def test_gitignore_drops_node_entries_and_keeps_secret_ignores():
    lines = (ROOT / ".gitignore").read_text().splitlines()
    for gone in (".servo/design-eval/node_modules/", ".servo/design-eval/shots/",
                 ".servo/design-eval/ledger.jsonl"):
        assert gone not in lines, gone
    # the old private config and state may still sit in a checkout: keep them unstageable
    for kept in ("gauge.config.json", "dashboard.config.json", ".gauge/",
                 ".env", ".env.*", "*.pem", "*.key", "secrets/", "credentials/"):
        assert kept in lines, kept


def test_readme_describes_v1_without_a_server():
    text = (ROOT / "README.md").read_text()
    assert "docs/releases/gauge-v1.md" in text
    for n in range(19, 24):
        assert f"docs/decisions/adr-00{n}-" in text, n
    for word in ("localhost", "server", "dashboard", "npm"):
        assert word not in text.lower(), word

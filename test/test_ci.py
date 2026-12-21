"""Slice 017-03: CI and commit-title gate.

Workflows are read as text (no YAML parser in the standard library). AC 5, a green run on
GitHub, is checked after the push.
"""

import ast
import json
import re

from conftest import ROOT

WORKFLOWS = ROOT / ".github" / "workflows"

# hopper main at 6df464c (the same as servo v1-poc).
HOPPER_ACTIONS = {
    "actions/checkout": {"v7", "v4"},  # v4 only in jig-check.yml, as hopper's
    "actions/setup-python": {"v6"},
    "amannn/action-semantic-pull-request": {"v5"},
    "googleapis/release-please-action": {"v4"},
}
HOPPER_RUFF = "ruff==0.15.17"
JIG_REF = "718b49ffa0c0e0b81c4a6ceae4120de14864a353"  # tag v3.0.0-beta.14
JIG_TAG = "v3.0.0-beta.14"


def text(name):
    return (WORKFLOWS / name).read_text()


def steps_run(workflow):
    return re.findall(r"^\s+run: (.+)$", workflow, re.M)


def test_ci_runs_on_prs_and_main_pushes_on_both_pythons():
    ci = text("ci.yml")
    assert re.search(r'^"on":\n  pull_request:\n  push:\n    branches: \[main\]$', ci, re.M)
    assert 'python-version: ["3.9", "3.12"]' in ci
    assert "fail-fast: false" in ci
    run = steps_run(ci)
    for command in ("python3 -m pytest", f"pipx run --spec {HOPPER_RUFF} ruff check .",
                    "python3 scripts/validate_manifests.py",
                    "python3 scripts/build_host_packages.py --check"):
        assert any(r.startswith(command) for r in run), (command, run)
    assert "continue-on-error" not in ci and "|| true" not in ci


def test_code_parses_as_python_39():
    files = sorted([*ROOT.glob("gauge/*.py"), *ROOT.glob("test/*.py"), *ROOT.glob("scripts/*.py"),
                    ROOT / "bin" / "gauge"])
    assert files
    for path in files:
        ast.parse(path.read_text(), str(path), feature_version=(3, 9))


def test_pr_title_gate():
    gate = text("pr-title.yml")
    assert re.search(r"^  pull_request:\n    types: \[opened, edited, synchronize, reopened\]$",
                     gate, re.M)
    assert "uses: amannn/action-semantic-pull-request@" in gate
    types = re.search(r"types: \|\n((?:\s+\w+\n)+)", gate).group(1).split()
    assert types == ["feat", "fix", "perf", "docs", "chore", "refactor", "test", "build", "ci"]
    assert "requireScope: true" in gate
    assert "subjectPattern: ^[a-z].*[^.]$" in gate


def test_jig_check_fetches_a_pinned_checker_not_the_pr_head():
    wf = text("jig-check.yml")
    assert "JIG_REPO: ramboz/jig" in wf
    assert f"JIG_REF: {JIG_REF}" in wf
    assert "repository: ${{ env.JIG_REPO }}" in wf and "ref: ${{ env.JIG_REF }}" in wf
    run = steps_run(wf)
    assert 'python3 "$JIG" lint' in run
    assert 'python3 "$JIG" check --pr --strict' in run  # gaps fail, not warn (jig spec 152)


def test_jig_ref_matches_the_plugin_pin():
    settings = json.loads((ROOT / ".claude/settings.json").read_text())
    assert settings["extraKnownMarketplaces"]["jig-v3"]["source"]["ref"] == JIG_TAG
    assert f"# tag {JIG_TAG}" in text("jig-check.yml")
    agents = (ROOT / "AGENTS.md").read_text()
    assert f"copilot plugin marketplace add ramboz/jig#{JIG_TAG}" in agents
    assert f"codex plugin marketplace add ramboz/jig#{JIG_TAG}" in agents


def test_actions_match_hopper_versions():
    for name in ("ci.yml", "pr-title.yml", "jig-check.yml", "release.yml"):
        uses = re.findall(r"uses: ([\w./-]+)@(\S+)", text(name))
        assert uses, name
        for action, version in uses:
            assert version in HOPPER_ACTIONS[action], (name, action, version)


def test_codeowners_cover_the_gate_files():
    owners = (ROOT / ".github/CODEOWNERS").read_text().splitlines()
    rules = {line.split()[0]: line.split()[1:] for line in owners
             if line.strip() and not line.startswith("#")}
    for path in ("/.github/workflows/", "/.github/CODEOWNERS", "/.claude/settings.json",
                 "/docs/conventions.md", "/.github/plugin/", "/.claude-plugin/",
                 "/.codex-plugin/", "/.agents/", "/scripts/",
                 "/.github/release-please-config.json",
                 "/.github/.release-please-manifest.json"):
        assert rules.get(path) == ["@ramboz"], path

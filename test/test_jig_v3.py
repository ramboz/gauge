"""Slice 017-02: jig v3 as a plugin; the v2 scaffold retired."""

import json
import os
import re
import shutil
import subprocess

import pytest
from conftest import ROOT

JIG_TAG = "fb6e1cb91c12946557cf9340862b892623cdb5e2"  # jig v3-poc (spec 146), until tagged


def test_settings_pin_the_jig_v3_marketplace():
    data = json.loads((ROOT / ".claude/settings.json").read_text())
    src = data["extraKnownMarketplaces"]["jig-v3"]["source"]
    assert src == {"source": "github", "repo": "ramboz/jig", "ref": JIG_TAG}
    assert data["enabledPlugins"] == {"jig-v3@jig-v3": True}


def test_no_jig_plugin_is_copied_in():
    hits = [p for p in ROOT.rglob("SKILL.md") if ".git" not in p.parts]
    assert not [p for p in hits if p.parent.name in ("build", "review", "spec", "fix", "decide",
                                                       "adopt")]
    assert not list(ROOT.glob("**/jig/check.py"))


def test_settings_file_is_tracked_but_local_claude_state_is_not():
    lines = (ROOT / ".gitignore").read_text().splitlines()
    assert ".claude/*" in lines and "!.claude/settings.json" in lines
    assert ".claude/" not in lines


def test_agents_guide_and_claude_pointer():
    text = (ROOT / "AGENTS.md").read_text()
    for needle in (
        "claude plugin install jig-v3@jig-v3",
        f"copilot plugin marketplace add ramboz/jig#{JIG_TAG}",
        f"codex plugin marketplace add ramboz/jig#{JIG_TAG}",
        "Jig-Spec",
        "Python 3",
        "read-only",
        "price table",
        "unknown",
    ):
        assert needle in text, needle
    assert (ROOT / "CLAUDE.md").read_text().strip() == "@AGENTS.md"


V2_GONE = ("scaffold.json", "docs/workflow.md", "docs/memory", "docs/specs/README.md")


def test_v2_scaffold_is_gone():
    for rel in V2_GONE:
        assert not (ROOT / rel).exists(), rel


def test_gitignore_drops_jig_v2_markers_but_keeps_their_lines():
    text = (ROOT / ".gitignore").read_text()
    assert "jig secret-ignore" not in text
    lines = text.splitlines()
    for kept in (".env", ".env.*", "!.env.example", "*.pem", "*.key", "secrets/",
                 "credentials/"):
        assert kept in lines, kept


V3 = {"draft", "ready", "done"}
STATUS = re.compile(r"^status:\s*(.*?)\s*$", re.M)


def spec_files():
    for d in sorted((ROOT / "docs/specs").iterdir()):
        if d.is_dir():
            yield d / "spec.md"
            yield from sorted(d.glob("slice-*.md"))


def test_every_spec_and_slice_has_a_v3_status():
    for f in spec_files():
        m = STATUS.search(f.read_text().split("---", 2)[1])
        assert m and m.group(1).lower() in V3, f


# Files whose v2 status had no v3 equivalent: the old value stays as a note.
MAPPED = {
    "003-sessions-panel/spec.md": "ABANDONED",
    "003-sessions-panel/slice-01-sessions-scan-and-render.md": "ABANDONED",
    "003-sessions-panel/slice-02-recency-expand-toggle.md": "ABANDONED",
    "003-sessions-panel/slice-03-pr-badges.md": "ABANDONED",
    "005-central-observation-ingest-boundary/slice-01-authenticated-ingest-endpoint.md":
        "DEFERRED",
    "005-central-observation-ingest-boundary/slice-02-freshness-aging-for-silent-projects.md":
        "DEFERRED",
    "006-edge-collection-client/slice-01-local-observation-emitter.md": "DEFERRED",
    "006-edge-collection-client/slice-02-trigger-and-authenticated-push.md": "DEFERRED",
    "006-edge-collection-client/slice-03-project-declared-goal-and-deadline.md": "DEFERRED",
    "008-generic-doc-adapter/slice-03-completion-vocabulary.md": "DEFERRED",
}


def test_mapped_files_keep_their_old_status_as_a_note():
    for rel, old in MAPPED.items():
        text = (ROOT / "docs/specs" / rel).read_text()
        assert STATUS.search(text).group(1) == "draft", rel
        assert f"v2 status: `{old}`" in text, rel


def find_jig():
    return os.environ.get("GAUGE_JIG") or shutil.which("jig")


@pytest.mark.skipif(not find_jig(), reason="no jig command ($GAUGE_JIG or jig on PATH)")
def test_jig_lint_is_clean():
    out = subprocess.run([find_jig(), "lint", "docs/specs"], cwd=ROOT, capture_output=True,
                         text=True)
    assert out.returncode == 0, out.stdout + out.stderr


def test_conventions_rewritten_for_python_and_jig_v3():
    text = (ROOT / "docs/conventions.md").read_text()
    for needle in ("Python 3.9", "pytest", "ruff", "jig v3", "Never write to",
                   "provenance", "unknown", "secret", "sensitive"):
        assert needle in text, needle
    for gone in ("wizard-generated", "spec-workflow", "project-dashboard", "Node", "npm"):
        assert gone not in text, gone


def test_closed_adrs_are_untouched_by_adoption():
    from test_skeleton import EXPECTED, KEPT, digest

    files, key = KEPT["closed ADRs 0001-0018"]
    assert digest(files()) == EXPECTED[key]


def test_no_v2_getting_started_doc_left():
    assert not (ROOT / "docs/adoption-readiness.md").exists()
    assert "specs/README.md" not in (ROOT / "docs/bugs/README.md").read_text()

"""Slice 022-02: set-up docs and skill note for the Claude Code statusline."""

import json
import re

from conftest import ROOT


def section(text, heading):
    m = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    assert m, heading
    return m.group(1)


# AC 1, AC 2: the README section
def test_readme_statusline_section():
    s = section((ROOT / "README.md").read_text(), "Claude Code statusline")
    assert "~/.claude/settings.json" in s
    assert '"statusLine"' in s and '"type": "command"' in s
    assert re.search(r'"command": "[^"]*gauge statusline"', s)
    assert "plugin cannot set" in s
    assert "90 days" in s  # 024-02 replaced "computed live" with the cache


def json_blocks(text):
    return [json.loads(b) for b in re.findall(r"```json\n(.*?)```", text, re.S)]


def statusline_block(text):
    [block] = [b for b in json_blocks(text) if "statusLine" in b]
    line = block["statusLine"]
    assert line["type"] == "command"
    return line["command"]


# AC 1: the README block is valid JSON for Claude Code's statusLine
def test_readme_block_is_valid_json():
    s = section((ROOT / "README.md").read_text(), "Claude Code statusline")
    assert statusline_block(s).endswith("bin/gauge statusline")


# AC 3: the skill shows the same block, as valid JSON, and never edits settings.json
def test_skill_shows_the_snippet_and_never_edits_settings():
    skill = (ROOT / "skills/gauge/SKILL.md").read_text()
    s = section(skill, "Claude Code statusline")
    assert "{{GAUGE}}" not in statusline_block(s)
    assert "echo {{GAUGE}}" in s
    assert "Never edit `settings.json`" in s
    assert "Claude Code only" in s.strip().split("\n\n")[0]  # said first
    for rel in ("hosts/claude/skills/gauge/SKILL.md",
                "hosts/codex/plugins/gauge/skills/gauge/SKILL.md",
                "hosts/copilot/.github/skills/gauge/SKILL.md"):
        packaged = section((ROOT / rel).read_text(), "Claude Code statusline")
        assert statusline_block(packaged) == "python3 /absolute/path/to/bin/gauge statusline"
    claude = (ROOT / "hosts/claude/skills/gauge/SKILL.md").read_text()
    assert 'echo python3 "${CLAUDE_PLUGIN_ROOT}/bin/gauge"' in claude


# AC 4: the speed follow-up is recorded with a trigger
def test_refinement_todo_records_the_speed_follow_up():
    todo = (ROOT / "docs/refinement-todo.md").read_text()
    m = re.search(r"^### [^\n]*statusline[^\n]*\n(.*?)(?=^##)", todo, re.M | re.S | re.I)
    assert m, "a statusline follow-up heading"
    body = " ".join(m.group(1).split())
    assert "closed periods" in body and "by commit" in body and "by finished day" in body
    assert "background refresh" in body and "**Trigger:**" in body

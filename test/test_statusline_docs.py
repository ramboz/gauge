"""Slice 022-02: set-up docs and skill note for the Claude Code statusline."""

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
    assert "90 days" in s and "live" in s


# AC 3: the skill shows the same block and never edits settings.json
def test_skill_shows_the_snippet_and_never_edits_settings():
    skill = (ROOT / "skills/gauge/SKILL.md").read_text()
    s = section(skill, "Claude Code statusline")
    assert '"statusLine"' in s and '"type": "command"' in s
    assert "{{GAUGE}} statusline" in s
    assert "Never edit" in s and "settings.json" in s
    packaged = (ROOT / "hosts/claude/skills/gauge/SKILL.md").read_text()
    assert 'python3 \\"${CLAUDE_PLUGIN_ROOT}/bin/gauge\\" statusline' in packaged \
        or '${CLAUDE_PLUGIN_ROOT}/bin/gauge" statusline' in packaged


# AC 4: the speed follow-up is recorded with a trigger
def test_refinement_todo_records_the_speed_follow_up():
    todo = (ROOT / "docs/refinement-todo.md").read_text()
    m = re.search(r"^### [^\n]*statusline[^\n]*\n(.*?)(?=^##)", todo, re.M | re.S | re.I)
    assert m, "a statusline follow-up heading"
    body = " ".join(m.group(1).split())
    assert "closed periods" in body and "by commit" in body and "by finished day" in body
    assert "background refresh" in body and "**Trigger:**" in body

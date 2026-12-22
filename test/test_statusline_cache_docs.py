"""Slice 024-02: docs for the cached statusline."""

import re

from conftest import ROOT
from test_statusline_docs import section


def flat(text):
    return " ".join(text.split())


# AC 1: the README describes the cache, not a live line
def test_readme_describes_the_cache():
    s = flat(section((ROOT / "README.md").read_text(), "Claude Code statusline"))
    assert "15 minutes" in s and "background" in s
    assert "· 20m" in s and "…" in s
    assert "<user cache>/gauge/statusline/" in s
    assert "computed live" not in s


# AC 2: the speed item records the cache as done, the measured cost and the rest
def test_refinement_todo_speed_item():
    todo = (ROOT / "docs/refinement-todo.md").read_text()
    m = re.search(r"^### Statusline speed\n(.*?)(?=^##)", todo, re.M | re.S)
    assert m
    body = flat(m.group(1))
    assert "spec 024" in body.lower() and "12.5 s" in body
    for follow_up in ("one project", "jig sources", "closed periods"):
        assert follow_up in body, follow_up
    assert body.count("**Trigger:**") >= 1


# AC 3: spec 022's deviation log notes the replaced AC
def test_spec_022_notes_the_replaced_ac():
    log = flat((ROOT / "docs/specs/022-statusline/spec.md").read_text())
    assert re.search(r"024.{0,120}022-01 AC 7|022-01 AC 7.{0,120}024", log)

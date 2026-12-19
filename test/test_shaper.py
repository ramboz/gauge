"""Slice 018-03: the shaper adapter."""

from conftest import FIXTURES, write

from gauge import jig, shaper

REPO = FIXTURES / "repo"

PLAN = """# Release Plan: Checkout v3

## Status

`{status}` (owner decision, 2027-01-02)

Allowed statuses: `candidate`, `committed`, `shipping`, `shipped`, `dropped`.

## Appetite

- Two weeks, ship by 2027-02-14; covers 007-03 and 012.

## Solution Outline

- Text.

## JIG Handoff

- Candidate JIG specs or slices: 007, 008-02.
"""


def test_reads_slug_title_status_from_the_fixture():
    got = shaper.read(REPO)
    assert got["warnings"] == []
    [rel] = got["releases"]
    assert (rel["slug"], rel["title"], rel["status"]) == ("checkout-v2", "Checkout v2",
                                                          "committed")
    assert rel["path"] == "docs/releases/checkout-v2.md"


def test_every_allowed_status_and_an_unknown_one(tmp_path):
    for status in ("candidate", "committed", "shipping", "shipped", "dropped", "paused"):
        write(tmp_path, f"docs/releases/r-{status}.md", PLAN.format(status=status))
    write(tmp_path, "docs/releases/no-status.md", "# Release Plan: X\n\n## Appetite\n\nx\n")
    got = shaper.read(tmp_path)
    by = {r["slug"]: r["status"] for r in got["releases"]}
    assert by == {"r-candidate": "candidate", "r-committed": "committed",
                  "r-shipping": "shipping", "r-shipped": "shipped", "r-dropped": "dropped",
                  "r-paused": "unknown", "no-status": "unknown"}
    assert sorted(w.split(":")[1].strip() for w in got["warnings"]) == ["no-status", "r-paused"]


def test_appetite_and_handoff_are_raw_text_and_never_mined(tmp_path):
    write(tmp_path, "docs/releases/checkout-v3.md", PLAN.format(status="committed"))
    [rel] = shaper.read(tmp_path)["releases"]
    assert rel["appetite"] == "- Two weeks, ship by 2027-02-14; covers 007-03 and 012."
    assert rel["handoff"] == "- Candidate JIG specs or slices: 007, 008-02."
    others = {k: v for k, v in rel.items() if k not in ("appetite", "handoff")}
    for value in others.values():
        for token in ("2027-02-14", "007-03", "008-02", "two weeks"):
            assert token not in str(value).lower(), (token, value)
    assert set(rel) == {"slug", "title", "status", "path", "appetite", "handoff"}


def test_dangling_release_link_warns_like_the_fixture_expects():
    specs = jig.read(REPO)["specs"]
    warnings = shaper.dangling(specs, shaper.read(REPO)["releases"])
    assert warnings == ["spec 008: release 'no-such-plan' has no docs/releases/no-such-plan.md"]


def test_no_releases_folder_is_empty_without_error(tmp_path):
    assert shaper.read(tmp_path) == {"releases": [], "warnings": []}


def test_files_that_are_not_safe_slugs_are_skipped(tmp_path):
    write(tmp_path, "docs/releases/README.md", "# Releases\n")
    write(tmp_path, "docs/releases/ok-1.md", PLAN.format(status="shipped"))
    got = shaper.read(tmp_path)
    assert [r["slug"] for r in got["releases"]] == ["ok-1"]

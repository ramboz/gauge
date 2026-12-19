"""shaper adapter: release plans in docs/releases/<slug>.md. Read-only.

Only the title and the status are read as data. Appetite and the JIG handoff are kept as
raw text for display; nothing is parsed out of them (ADR-0011, ADR-0018).
"""

from __future__ import annotations

import re
from pathlib import Path

STATUSES = ("candidate", "committed", "shipping", "shipped", "dropped")
SLUG = re.compile(r"[a-z0-9-]+")
TITLE = re.compile(r"# Release Plan: *(.+?) *")
BACKTICKED = re.compile(r"`([^`]*)`")


def _sections(text: str) -> dict:
    """`## Heading` -> its body, stripped."""
    out, name, body = {}, None, []
    for line in text.split("\n"):
        if line.startswith("## "):
            if name is not None:
                out[name] = "\n".join(body).strip()
            name, body = line[3:].strip(), []
        elif name is not None:
            body.append(line)
    if name is not None:
        out[name] = "\n".join(body).strip()
    return out


def read(repo) -> dict:
    """{"releases": [{slug, title, status, path, appetite, handoff}], "warnings": [...]}"""
    repo = Path(repo)
    folder = repo / "docs" / "releases"
    releases, warnings = [], []
    if not folder.is_dir():
        return {"releases": releases, "warnings": warnings}
    for f in sorted(folder.glob("*.md")):
        if not SLUG.fullmatch(f.stem):
            continue
        try:
            text = f.read_text(errors="replace")
        except OSError as e:
            warnings.append(f"shaper: {f.stem}: cannot read ({e})")
            continue
        first = text.split("\n", 1)[0]
        m = TITLE.fullmatch(first)
        sections = _sections(text)
        status_text = sections.get("Status", "")
        found = BACKTICKED.search(status_text)
        status = found.group(1).strip().lower() if found else None
        if status not in STATUSES:
            warnings.append(f"shaper: {f.stem}: no shaper status under '## Status' "
                            f"(got {status!r}); read as unknown")
            status = "unknown"
        releases.append({
            "slug": f.stem,
            "title": m.group(1) if m else None,
            "status": status,
            "path": f.relative_to(repo).as_posix(),
            "appetite": sections.get("Appetite"),
            "handoff": sections.get("JIG Handoff"),
        })
    return {"releases": releases, "warnings": warnings}


def dangling(specs: list, releases: list) -> list:
    """Warnings for specs whose `release:` names no plan file."""
    known = {r["slug"] for r in releases}
    out = []
    for s in specs:
        slug = s.get("release")
        if slug and slug not in known:
            num = str(s.get("id") or "")[:3]
            out.append(f"spec {num}: release '{slug}' has no docs/releases/{slug}.md")
    return out

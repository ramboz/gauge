"""jig v3 adapter: specs, slices, `release:` links and commit trailers. Read-only.

Prefers `jig status --json` (version 1); otherwise reads the spec and slice frontmatter
itself, files only. Slice `done_at` and trailers come from `git log`.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

SLUG = re.compile(r"^[a-z0-9-]+$")
SPEC_DIR = re.compile(r"^(\d{3})-")
SLICE_FILE = re.compile(r"^slice-(\d{2})-.*\.md$")
SPEC_TRAILER = re.compile(r"^Jig-Spec: *(.+?) *$", re.M)
BUG_TRAILER = re.compile(r"^Jig-Bug: *(.+?) *$", re.M)
REVIEW_TRAILER = re.compile(r"^Jig-Review: *(\S+)(?: .*?)?(?: covers:(\S+))? *$", re.M)
DONE_LINE = re.compile(r"^\+status:\s*done\s*$", re.I)


def _git(repo: Path, *args: str):
    try:
        out = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    except OSError:
        return None
    return out.stdout if out.returncode == 0 else None


def _jig_command():
    return os.environ.get("GAUGE_JIG") or shutil.which("jig")


def _frontmatter(path: Path) -> dict:
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return {}
    if not text.startswith("---\n"):
        return {}
    head = text[4:].split("\n---", 1)[0]
    out = {}
    for line in head.splitlines():
        key, sep, value = line.partition(":")
        if sep and key.strip() and not key.startswith((" ", "\t")):
            out[key.strip()] = value.strip().lower()
    return out


def _from_files(repo: Path) -> list:
    root = repo / "docs" / "specs"
    specs = []
    if not root.is_dir():
        return specs
    for d in sorted(p for p in root.iterdir() if p.is_dir() and SPEC_DIR.match(p.name)):
        fm = _frontmatter(d / "spec.md")
        slices = []
        for f in sorted(d.glob("slice-*.md")):
            m = SLICE_FILE.match(f.name)
            slices.append({
                "id": f"{d.name[:3]}-{m.group(1)}" if m else None,
                "path": f.relative_to(repo).as_posix(),
                "status": _frontmatter(f).get("status", "?"),
            })
        specs.append({"id": d.name, "path": (d / "spec.md").relative_to(repo).as_posix(),
                      "status": fm.get("status", "?"), "release": fm.get("release") or None,
                      "slices": slices})
    return specs


def _from_jig(repo: Path, warnings: list):
    cmd = _jig_command()
    if not cmd:
        return None
    try:
        out = subprocess.run([cmd, "status", "--json"], cwd=repo, capture_output=True,
                             text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        warnings.append(f"jig: `jig status --json` failed ({e}); read the spec files instead")
        return None
    try:
        data = json.loads(out.stdout) if out.returncode == 0 else None
    except ValueError:
        data = None
    if not isinstance(data, dict):
        warnings.append(f"jig: `jig status --json` gave no JSON (exit {out.returncode}); "
                        "read the spec files instead")
        return None
    if data.get("version") != 1:
        warnings.append(f"jig: `jig status --json` is version {data.get('version')}, "
                        "gauge reads version 1; read the spec files instead")
        return None
    specs = []
    for s in data.get("specs") or []:
        specs.append({"id": s.get("id"), "path": s.get("path"), "status": s.get("status"),
                      "release": s.get("release"),
                      "slices": [{"id": x.get("id"), "path": x.get("path"),
                                  "status": x.get("status")} for x in s.get("slices") or []]})
    return specs


def _done_at(repo: Path) -> dict:
    """slice path -> commit time (ISO) of the first commit that set `status: done`."""
    log = _git(repo, "log", "--reverse", "--format=%x1e%cI", "-p", "--unified=0",
               "--no-renames", "--", "docs/specs")
    found, when, path = {}, None, None
    for line in (log or "").split("\n"):
        if line.startswith("\x1e"):
            when = line[1:].strip()
        elif line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
        elif path and path not in found and DONE_LINE.match(line):
            found[path] = when
    return found


def read(repo) -> dict:
    """Specs and slices of one project: {"source", "specs", "slices", "warnings"}."""
    repo = Path(repo)
    warnings: list = []
    specs = None
    if (repo / "docs" / "specs").is_dir():
        specs = _from_jig(repo, warnings)
    source = "jig status --json"
    if specs is None:
        specs, source = _from_files(repo), "frontmatter"
    done = _done_at(repo) if specs else {}
    slices = []
    for s in specs:
        num = (s.get("id") or "")[:3]
        if s["release"] is not None and not SLUG.match(str(s["release"])):
            warnings.append(f"jig: spec {num}: release {s['release']!r} is not a safe slug; "
                            "ignored")
            s["release"] = None
        for x in s["slices"]:
            slices.append({**x, "spec": num, "release": s["release"],
                           "done_at": done.get(x["path"]) if x["status"] == "done" else None})
    return {"source": source, "specs": specs, "slices": slices, "warnings": warnings}


def _ids(value: str) -> list:
    return [v.strip() for v in value.split(",") if v.strip()]


def trailers(repo) -> dict:
    """commit sha -> {"at", "slices", "bugs", "reviews"} for commits with jig trailers."""
    log = _git(Path(repo), "log", "--format=%x1e%H%x1f%cI%x1f%B")
    out = {}
    for rec in (log or "").split("\x1e")[1:]:
        sha, at, body = (rec.split("\x1f", 2) + ["", ""])[:3]
        slices = [i for m in SPEC_TRAILER.findall(body) for i in _ids(m)]
        bugs = [i for m in BUG_TRAILER.findall(body) for i in _ids(m)]
        reviews = [{"verdict": v, "covers": _ids(c)} for v, c in REVIEW_TRAILER.findall(body)]
        if slices or bugs or reviews:
            out[sha.strip()] = {"at": at, "slices": slices, "bugs": bugs, "reviews": reviews}
    return out

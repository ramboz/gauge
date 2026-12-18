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
from datetime import datetime, timezone
from pathlib import Path

SLUG = re.compile(r"[a-z0-9-]+")  # used with fullmatch: `$` would accept a trailing newline
SPEC_DIR = re.compile(r"^(\d{3})-")
SLICE_FILE = re.compile(r"^slice-(\d{2})-.*\.md$")
TRAILER = re.compile(r"^(Jig-[A-Za-z]+):\s*(.*?)\s*$")
REVIEW = re.compile(r"^(\S+)(?: .*?)?(?: covers:(\S+))?$")
KEY_LINE = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*:|\(cherry picked from commit ")
# fullmatch; the key is case-sensitive, as in jig
DONE_LINE = re.compile(r"\+status:[ \t]*(?i:done)[ \t]*")


def _git(repo: Path, *args: str):
    try:
        out = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    except OSError:
        return None
    return out.stdout if out.returncode == 0 else None


def _utc(stamp: str):
    """A git %cI time as UTC `YYYY-MM-DDTHH:MM:SSZ`; git prints `Z` or `+00:00` by version
    and keeps the commit's own offset."""
    stamp = (stamp or "").strip()
    try:
        when = datetime.fromisoformat(stamp[:-1] + "+00:00" if stamp.endswith("Z") else stamp)
    except ValueError:
        return None
    if when.tzinfo is None:
        return None
    return when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _jig_command():
    return os.environ.get("GAUGE_JIG") or shutil.which("jig")


def _frontmatter(path: Path) -> dict:
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return {}
    return frontmatter(text)


def frontmatter(text: str) -> dict:
    """`key: value` pairs of a closed `---` frontmatter block, values lowercased."""
    lines = text.split("\n")
    if lines[0].rstrip() != "---":
        return {}
    try:
        end = next(i for i, line in enumerate(lines[1:], 1) if line.rstrip() == "---")
    except StopIteration:
        return {}  # unterminated: jig reads no status either
    out = {}
    for line in lines[1:end]:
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
    if type(data.get("version")) is not int or data.get("version") != 1:
        warnings.append(f"jig: `jig status --json` is version {data.get('version')}, "
                        "gauge reads version 1; read the spec files instead")
        return None
    raw = data.get("specs")
    if not isinstance(raw, list) or not all(
            isinstance(s, dict) and isinstance(s.get("slices", []), list)
            and all(isinstance(x, dict) for x in s.get("slices", [])) for s in raw):
        warnings.append("jig: `jig status --json` has an unexpected shape; "
                        "read the spec files instead")
        return None
    specs = []
    for s in raw:
        specs.append({"id": s.get("id"), "path": s.get("path"), "status": s.get("status"),
                      "release": s.get("release"),
                      "slices": [{"id": x.get("id"), "path": x.get("path"),
                                  "status": x.get("status")} for x in s.get("slices") or []]})
    return specs


def _done_at(repo: Path) -> dict:
    """slice path -> commit time (ISO) of the first commit that set `status: done`."""
    # --relative: paths relative to the project folder, which may sit below the git top level
    log = _git(repo, "log", "--reverse", "--format=%x1e%cI", "-p", "--unified=0",
               "--no-renames", "--relative", "--no-color", "--src-prefix=a/",
               "--dst-prefix=b/", "--", "docs/specs")
    found, when, path = {}, None, None
    for line in (log or "").split("\n"):
        if line.startswith("\x1e"):
            when = _utc(line[1:])
        elif line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else None
        elif path and path not in found and DONE_LINE.fullmatch(line):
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
        m = SPEC_DIR.match(str(s.get("id") or ""))
        num = m.group(1) if m else None
        if s["release"] is not None and not (isinstance(s["release"], str)
                                             and SLUG.fullmatch(s["release"])):
            warnings.append(f"jig: spec {s.get('id')}: release {s['release']!r} "
                            "is not a safe slug; ignored")
            s["release"] = None
        for x in s["slices"]:
            slices.append({**x, "spec": num, "release": s["release"],
                           "done_at": done.get(x["path"]) if x["status"] == "done" else None})
    return {"source": source, "specs": specs, "slices": slices, "warnings": warnings}


def _ids(value: str) -> list:
    return [v.strip() for v in value.split(",") if v.strip()]


def closing_trailers(msg: str) -> list:
    """The trailer lines closing a commit message, the way jig reads them (jig v3
    gitx._closing_trailers): the run of last paragraphs made only of `Key: value` lines,
    which may be split by blank lines. Prose stops the run; the subject never counts; an
    indented line continues the one above."""
    block: list = []
    for para in reversed(re.split(r"\n\s*\n", msg.strip())[1:]):
        lines = re.sub(r"\n[ \t]+", " ", para).splitlines()
        if not all(KEY_LINE.match(ln) for ln in lines):
            break
        block = lines + block
    return block


def trailers(repo) -> dict:
    """commit sha -> {"at", "slices", "bugs", "reviews"} for commits with jig trailers.

    Only the closing trailer lines count, as jig reads them; only commits touching the
    project folder are read."""
    log = _git(Path(repo), "log", "--format=%x1e%H%x1f%cI%x1f%B", "--", ".")
    out = {}
    for rec in (log or "").split("\x1e")[1:]:
        sha, at, body = (rec.split("\x1f", 2) + ["", ""])[:3]
        slices, bugs, reviews = [], [], []
        for line in closing_trailers(body):
            m = TRAILER.match(line)
            if not m:
                continue
            key, value = m.groups()
            if key == "Jig-Spec":
                slices += _ids(value)
            elif key == "Jig-Bug":
                bugs += _ids(value)
            elif key == "Jig-Review":
                r = REVIEW.match(value)
                reviews.append({"verdict": r.group(1), "covers": _ids(r.group(2) or "")})
        if slices or bugs or reviews:
            out[sha.strip()] = {"at": _utc(at), "slices": slices, "bugs": bugs, "reviews": reviews}
    return out

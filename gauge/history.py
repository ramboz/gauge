"""Release progress over time, reconstructed from git history (spec 020-01). Read-only.

A release's progress at a time is done / total over the slices of the specs whose
`release:` is that slug. Each commit that changes a slice's `status:` or a spec's
`release:` adds one point to the releases it touches.
"""

from __future__ import annotations

import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

from gauge.jig import _utc

SPEC_FILE = re.compile(r"docs/specs/(\d{3})-[^/]+/spec\.md")
SLICE_FILE = re.compile(r"docs/specs/(\d{3})-[^/]+/slice-(\d{2})-[^/]*\.md")
KEY = re.compile(r"(status|release):[ \t]*(.*?)[ \t]*")


def _git(repo, *args):
    try:
        out = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    except OSError:
        return None
    return out.stdout if out.returncode == 0 else None


def _frontmatter_values(text: str) -> dict:
    lines = text.split("\n")
    if not lines or lines[0].strip() != "---":
        return {}
    out = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        m = KEY.fullmatch(line)
        if m:
            out[m.group(1)] = m.group(2).lower()
    return out


class _State:
    """Per spec: release; per slice: (spec, status)."""

    def __init__(self):
        self.release, self.slices = {}, {}

    def apply(self, path: str, values: dict, deleted: bool = False):
        spec = SPEC_FILE.fullmatch(path)
        sl = SLICE_FILE.fullmatch(path)
        if spec:
            if deleted:
                self.release.pop(spec.group(1), None)
            elif "release" in values:
                self.release[spec.group(1)] = values["release"] or None
        elif sl:
            sid = f"{sl.group(1)}-{sl.group(2)}"
            if deleted:
                self.slices.pop(path, None)
            elif "status" in values or path not in self.slices:
                self.slices[path] = (sid, values.get("status", self.slices.get(
                    path, (sid, None))[1]))

    def counts(self) -> dict:
        out = {}
        for sid, status in self.slices.values():
            rel = self.release.get(sid[:3])
            if rel:
                done, total = out.get(rel, (0, 0))
                out[rel] = (done + (status == "done"), total + 1)
        return out


def _baseline(repo, base: str, state: _State):
    listing = _git(repo, "ls-tree", "-r", "--name-only", "--full-name", base, "--",
                   "docs/specs")
    prefix = (_git(repo, "rev-parse", "--show-prefix") or "").strip()
    for full in (listing or "").split("\n"):
        rel = full[len(prefix):] if prefix and full.startswith(prefix) else full
        if SPEC_FILE.fullmatch(rel) or SLICE_FILE.fullmatch(rel):
            text = _git(repo, "show", f"{base}:{full}") or ""
            state.apply(rel, _frontmatter_values(text))


def series(repo, history_days: int = 120, now=None) -> dict:
    """{"series": {release: [{"at", "done", "total"}]}, "warnings": [...]}"""
    repo = Path(repo)
    if _git(repo, "rev-parse", "--git-dir") is None:
        return {"series": {}, "warnings": [f"history: {repo.name} is not a git repository"]}
    now = now or datetime.now(timezone.utc)
    cutoff = (now - timedelta(days=history_days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    state = _State()
    base = (_git(repo, "rev-list", "-1", f"--before={cutoff}", "HEAD") or "").strip()
    if base:
        _baseline(repo, base, state)
    rng = [f"{base}..HEAD"] if base else ["HEAD"]
    log = _git(repo, "log", "--reverse", *rng, "--format=%x1e%cI", "-p", "--unified=0",
               "--no-renames", "--relative", "--no-color", "--src-prefix=a/",
               "--dst-prefix=b/", "--", "docs/specs") or ""
    out: dict = {}
    for commit in log.split("\x1e")[1:]:
        lines = commit.split("\n")
        when = _utc(lines[0])
        before = state.counts()
        touched = set()
        path, old_path, changes = None, None, {}
        for line in lines[1:] + ["diff --git end"]:
            if line.startswith("diff --git"):
                if path or old_path:
                    target = path or old_path
                    state.apply(target, changes, deleted=path is None)
                    if changes or path is None:  # a status/release line, or a deletion
                        touched.add(target)
                path, old_path, changes = None, None, {}
            elif line.startswith("--- "):
                old_path = line[6:] if line.startswith("--- a/") else None
            elif line.startswith("+++ "):
                path = line[6:] if line.startswith("+++ b/") else None
            elif line.startswith("+") and not line.startswith("+++"):
                m = KEY.fullmatch(line[1:])
                if m:
                    changes[m.group(1)] = m.group(2).lower()
        after = state.counts()
        for rel in sorted(set(before) | set(after)):
            if before.get(rel) != after.get(rel) or _touches(state, touched, rel):
                done, total = after.get(rel, (0, 0))
                out.setdefault(rel, []).append({"at": when, "done": done, "total": total})
    return {"series": out, "warnings": []}


def _touches(state: _State, touched: set, rel: str) -> bool:
    for path in touched:
        spec = SPEC_FILE.fullmatch(path) or SLICE_FILE.fullmatch(path)
        if spec and state.release.get(spec.group(1)) == rel:
            return True
    return False

"""Release progress over time, reconstructed from git history (spec 020-01). Read-only.

A release's progress at a time is done / total over the slices of the specs whose
`release:` is that slug. Each commit that changes a slice's `status:` or a spec's
`release:` adds one point to the releases it touches. Changed files are read whole at
each commit and their frontmatter parsed as the jig adapter does; merges count along the
first-parent line, so the last state is HEAD's.
"""

from __future__ import annotations

import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

from gauge.jig import SLUG, _utc, frontmatter

SPEC_FILE = re.compile(r"docs/specs/(\d{3})-[^/]+/spec\.md")
SLICE_FILE = re.compile(r"docs/specs/(\d{3})-[^/]+/slice-(\d{2})-[^/]*\.md")


def _git(repo, *args):
    try:
        out = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    except OSError:
        return None
    return out.stdout if out.returncode == 0 else None


def _contents(repo, wanted: list) -> list:
    """Text of each `rev:path` in `wanted`, in order, via one `git cat-file --batch`."""
    if not wanted:
        return []
    proc = subprocess.run(["git", "-C", str(repo), "cat-file", "--batch"],
                          input="".join(w + "\n" for w in wanted).encode(),
                          capture_output=True)
    data, out, i = proc.stdout, [], 0
    for _ in wanted:
        nl = data.index(b"\n", i)
        header = data[i:nl].decode(errors="replace").split()
        i = nl + 1
        if len(header) == 3 and header[1] == "blob":
            size = int(header[2])
            out.append(data[i:i + size].decode(errors="replace"))
            i += size + 1
        else:
            out.append("")
    return out


class _State:
    """spec -> release; slice path -> (slice id, status)."""

    def __init__(self):
        self.release, self.slices = {}, {}

    def key_of(self, path: str):
        spec, sl = SPEC_FILE.fullmatch(path), SLICE_FILE.fullmatch(path)
        if spec:
            return ("release", spec.group(1))
        if sl:
            return ("status", path)
        return None

    def get(self, key):
        kind, name = key
        if kind == "release":
            return self.release.get(name)
        return self.slices.get(name, (None, None))[1] if name in self.slices else "<absent>"

    def set(self, path: str, text):
        """Apply one file's new content (None: deleted)."""
        kind, name = self.key_of(path)
        values = frontmatter(text) if text is not None else None
        if kind == "release":
            rel = values.get("release") if values is not None else None
            if values is None:
                self.release.pop(name, None)
            else:  # as jig.read: a release that is not a safe slug is ignored
                self.release[name] = rel if rel and SLUG.fullmatch(rel) else None
        else:
            if values is None:
                self.slices.pop(name, None)
            else:
                m = SLICE_FILE.fullmatch(path)
                self.slices[name] = (f"{m.group(1)}-{m.group(2)}", values.get("status"))

    def counts(self) -> dict:
        out = {}
        for sid, status in self.slices.values():
            rel = self.release.get(sid[:3])
            if rel:
                done, total = out.get(rel, (0, 0))
                out[rel] = (done + (status == "done"), total + 1)
        return out

    def releases_of(self, key):
        kind, name = key
        spec = name if kind == "release" else SLICE_FILE.fullmatch(name).group(1)
        rel = self.release.get(spec)
        return {rel} if rel else set()


def series(repo, history_days: int = 120, now=None) -> dict:
    """{"series": {release: [{"at", "done", "total"}]}, "warnings": [...]}"""
    repo = Path(repo)
    if _git(repo, "rev-parse", "--git-dir") is None:
        return {"series": {}, "warnings": [f"history: {repo.name} is not a git repository"]}
    prefix = (_git(repo, "rev-parse", "--show-prefix") or "").strip()
    now = now or datetime.now(timezone.utc)
    cutoff = (now - timedelta(days=history_days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    state = _State()
    base = (_git(repo, "rev-list", "-1", "--first-parent", f"--before={cutoff}", "HEAD")
            or "").strip()
    if base:
        listing = _git(repo, "ls-tree", "-r", "--name-only", base, "--", "docs/specs") or ""
        paths = [p for p in listing.split("\n") if p and state.key_of(p)]
        for path, text in zip(paths, _contents(repo, [f"{base}:{prefix}{p}" for p in paths])):
            state.set(path, text)
    rng = f"{base}..HEAD" if base else "HEAD"
    log = _git(repo, "log", "--reverse", "--first-parent", "--diff-merges=first-parent",
               rng, "--format=%x1e%H %cI", "--name-status", "--no-renames", "--relative",
               "--", "docs/specs")
    if log is None:
        return {"series": {}, "warnings": [f"history: git log failed in {repo.name}"]}
    # The state at the window's start is each release's first point (bug 003), so a
    # release that existed before the window keeps its history inside it.
    out: dict = {rel: [{"at": cutoff, "done": done, "total": total}]
                 for rel, (done, total) in sorted(state.counts().items())}
    seeded = set(out)
    for block in log.split("\x1e")[1:]:
        lines = [x for x in block.split("\n") if x.strip()]
        sha, when = lines[0].split(" ", 1)
        changed = []
        for line in lines[1:]:
            status, _, path = line.partition("\t")
            if state.key_of(path):
                changed.append((status, path))
        texts = _contents(repo, [f"{sha}:{prefix}{p}" for s, p in changed if s != "D"])
        before = state.counts()
        touched = set()
        for status, path in changed:
            key = state.key_of(path)
            old, old_rel = state.get(key), state.releases_of(key)
            state.set(path, None if status == "D" else texts.pop(0))
            if state.get(key) != old:
                touched |= old_rel | state.releases_of(key)
        after = state.counts()
        for rel in sorted(set(before) | set(after)):
            if before.get(rel) != after.get(rel) or rel in touched:
                done, total = after.get(rel, (0, 0))
                out.setdefault(rel, []).append({"at": _utc(when), "done": done,
                                                "total": total})
    # A release that existed before the window and never changed inside it is idle,
    # not unknown: close its series at `now` with the same state.
    stamp = now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for rel in seeded:
        points = out[rel]
        if len(points) == 1 and points[0]["at"] < stamp:
            points.append(dict(points[0], at=stamp))
    return {"series": out, "warnings": []}

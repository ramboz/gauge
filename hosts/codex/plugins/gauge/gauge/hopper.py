"""hopper adapter: dispatch pass records and claim branches. Read-only.

The pass record follows hopper's slice 001-03, one line per pass; it is read tolerantly:
missing fields read as null, and the run id falls back to the `PEGBOARD_RUN_ID=` in the
launched command. Field names live in FIELDS only; hopper no longer writes `verdict`, but
older records have it.

hopper 001-04 (draft) adds `publish`, `pr` and a `started` line before the command runs. Its
closing line, `launched` or `launch-failed`, has the same run id, and the two count as one
pass. `started` alone is a pass still running or killed.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from collections import Counter
from pathlib import Path

FIELDS = ("at", "slice", "host", "outcome", "verdict", "reasons", "branch", "run_id",
          "command", "exit", "publish", "pr")
LAUNCHED = ("started", "launched")  # the command ran, unlike `launch-failed`
RUN_ID = re.compile(r"(?:^|[\s'\"])PEGBOARD_RUN_ID=['\"]?([^\s'\"]+)")
CLAIM = re.compile(r"refs/heads/(hopper/(\d{3}-\d{2}))$")


def _merge(passes: list) -> list:
    """Drop each `started` line that a later line with the same run id replaces."""
    out, later = [], set()
    for p in reversed(passes):
        rid = p["run_id"] if isinstance(p["run_id"], str) else None
        if p["outcome"] == "started" and rid in later:
            continue
        if rid:
            later.add(rid)
        out.append(p)
    return out[::-1]


def launched(passes: list) -> dict:
    """run id -> slice, for the runs hopper launched (finished, running or killed)."""
    return {p["run_id"]: p["slice"] for p in passes
            if p["run_id"] and isinstance(p["run_id"], str) and p["outcome"] in LAUNCHED}


def _passes(repo: Path, warnings: list) -> list:
    try:
        text = (repo / ".hopper" / "passes.jsonl").read_text(errors="replace")
    except OSError:
        return []
    out, bad = [], 0
    for line in text.split("\n"):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            row = None
        if not isinstance(row, dict):
            bad += 1
            continue
        rec = {k: row.get(k) for k in FIELDS}
        if not rec["run_id"] and isinstance(rec["command"], str):
            m = RUN_ID.search(rec["command"])
            rec["run_id"] = m.group(1) if m else None
        out.append(rec)
    if bad:
        warnings.append(f"hopper: passes.jsonl: skipped {bad} unreadable line(s)")
    return _merge(out)


def claims(repo, warnings: list) -> list:
    """[{slice, branch}] for `hopper/NNN-MM` branches on the `origin` remote."""
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    try:
        out = subprocess.run(["git", "-C", str(repo), "ls-remote", "--heads", "origin",
                              "hopper/*"], capture_output=True, text=True, timeout=30, env=env)
    except (OSError, subprocess.TimeoutExpired) as e:
        warnings.append(f"hopper: cannot list claim branches ({e})")
        return []
    if out.returncode != 0:
        reason = (out.stderr.strip().splitlines() or ["no origin remote"])[-1]
        warnings.append(f"hopper: cannot list claim branches ({reason})")
        return []
    found = [CLAIM.search(line) for line in out.stdout.split("\n")]
    return [{"slice": m.group(2), "branch": m.group(1)} for m in found if m]


def read(repo, remote: bool = True) -> dict:
    """{"passes", "claims", "summary", "warnings"}. `remote=False` skips ls-remote."""
    repo = Path(repo)
    warnings: list = []
    passes = _passes(repo, warnings)
    found = claims(repo, warnings) if remote else []
    outcomes = Counter(p["outcome"] if isinstance(p["outcome"], str) and p["outcome"]
                       else "unknown" for p in passes)
    return {"passes": passes, "claims": found,
            "summary": {"passes": len(passes), "outcomes": dict(sorted(outcomes.items()))},
            "warnings": warnings}

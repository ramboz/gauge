"""Host spend through jig's `cost.py --records`, run at a pinned jig commit (ADR-0022).

gauge never copies cost.py: it runs `$GAUGE_COST_PY` (a jig checkout's copy) or a copy
fetched once from GitHub at the pinned commit into the user cache, checked against its
pinned SHA-256. cost.py keeps each log's parsed result in gauge's own cache folder
(`--cache`, jig spec 155), so a repeat run reads only the logs that changed. Records are
checked against spend-record v1 before use. Sessions the host has not priced yet come
back as `not_yet_priced`; they never become an amount of 0.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

# jig v3-poc at the merge of jig PR #349 (spec 155), after tag v3.0.0-beta.14 (718b49f).
# Since that pin, cost.py gained `--cache DIR`, which keeps each log's parsed result so a
# repeat run reads only the logs that changed (bug 005). Output is the same with or
# without it, and the spend-record format is unchanged.
PIN = {
    "repo": "ramboz/jig",
    "commit": "96267fe1242e0d6504d5eaf76901fff0bac9d613",
    "path": "v3/tools/cost.py",
    "sha256": "44e935c00016f88d565b021b2d075dc31865f73ab6d09f4aaee4a8735eddc890",
}
RAW = "https://raw.githubusercontent.com/{repo}/{commit}/{path}"

# spend-record v1 (schemas/spend-record-v1.schema.json); a test keeps these in step.
REQUIRED = ("v", "host", "session", "at", "amount", "unit", "model", "agent", "skill",
            "project", "activity", "activity_source", "release", "spec", "slice",
            "item_source", "run_id")
ENUMS = {
    "host": ("claude", "copilot", "codex"),
    "unit": ("usd", "credits", "tokens"),
    "activity": ("shape", "spec", "architecture", "implement", "fix", "review", "evaluate",
                 "dispatch", "research", "other", None),
    "activity_source": ("tag", "subagent", "skill", "run", "guess", "none"),
    "item_source": ("tag", "run", "branch", "trailer", "file", "request", "none"),
}
NULLABLE_STR = ("model", "agent", "skill", "project", "release", "spec", "slice", "run_id")
# cost.py's own task words, for a record whose activity is missing or not in the schema.
TASKS = {"spec": "spec", "architecture": "architecture", "decide": "architecture",
         "implement": "implement", "build": "implement", "review": "review",
         "research": "research", "debug": "fix", "fix": "fix", "coordinate": "dispatch"}
SOURCES = {"agent": "subagent"}


class CostError(Exception):
    """Spend cannot be read; the CLI prints it and exits 2 (never reports zero)."""


def cache_dir() -> Path:
    base = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    return Path(base) / "gauge" / f"jig-{PIN['commit'][:12]}"


def records_cache() -> Path:
    """Where cost.py keeps parsed logs. Not per pin: an entry names the cost.py that made
    it, so a new pin reads each log again and replaces the entry."""
    base = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    return Path(base) / "gauge" / "cost-cache"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def locate() -> Path:
    """The cost.py to run: $GAUGE_COST_PY, else the pinned copy (fetched once)."""
    env = os.environ.get("GAUGE_COST_PY")
    if env:
        path = Path(env).expanduser()
        if not path.is_file():
            raise CostError(f"spend: GAUGE_COST_PY={env} is not a file")
        return path
    path = cache_dir() / "cost.py"
    if path.is_file() and _sha256(path) == PIN["sha256"]:
        return path
    url = RAW.format(**PIN)
    try:
        with urllib.request.urlopen(url, timeout=60) as resp:
            data = resp.read()
    except OSError as e:
        raise CostError(f"spend: cannot fetch jig cost.py at {PIN['commit'][:12]} "
                        f"({e}); set GAUGE_COST_PY to a jig checkout's v3/tools/cost.py") from None
    if hashlib.sha256(data).hexdigest() != PIN["sha256"]:
        raise CostError(f"spend: jig cost.py at {PIN['commit'][:12]} does not match its "
                        "pinned SHA-256; refusing to run it")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)
    return path


def problem(rec: dict):
    """Why `rec` is not a spend-record v1, or None."""
    missing = [k for k in REQUIRED if k not in rec]
    if missing:
        return f"missing {', '.join(missing)}"
    if rec["v"] != 1 or isinstance(rec["v"], bool):
        return "v is not 1"
    for key, allowed in ENUMS.items():
        if rec[key] not in allowed:
            return f"{key} {rec[key]!r}"
    if not isinstance(rec["session"], str) or not rec["session"]:
        return "session"
    if not isinstance(rec["at"], str):
        return "at"
    amount = rec["amount"]
    if not isinstance(amount, (int, float)) or isinstance(amount, bool) or amount < 0:
        return "amount"
    for key in NULLABLE_STR:
        if rec[key] is not None and not isinstance(rec[key], str):
            return key
    return None


def normalize(rec: dict) -> dict:
    """Map cost.py's own words onto the schema's where it left one out."""
    out = dict(rec)
    tags = dict(out.get("tags") or {})
    task = out.get("task")
    if out.get("activity") not in ENUMS["activity"] or (out.get("activity") is None and task):
        out["activity"] = TASKS.get(task, "other") if task else None
        if task and task not in TASKS:
            tags.setdefault("task", task)
    out["activity_source"] = SOURCES.get(out.get("activity_source"),
                                         out.get("activity_source"))
    if out["activity"] is None:
        out["activity_source"] = "none"
    out["tags"] = tags
    out["source_task"] = task
    return out


def run(since=None, host=None, timeout=600) -> dict:
    """{"records", "not_yet_priced": {host: [session]}, "unpriced": [unpriced lines],
    "warnings"}. Raises CostError."""
    script = locate()
    cmd = [sys.executable, "-I", str(script), "--records"]
    if since:
        cmd += ["--since", since]
    if host:
        cmd += ["--host", host]
    cached = cmd + ["--cache", str(records_cache())]
    try:
        out = subprocess.run(cached, capture_output=True, text=True, timeout=timeout)
        if out.returncode == 2 and "unrecognized arguments: --cache" in out.stderr:
            # a $GAUGE_COST_PY from before jig spec 155: the same records, read slowly
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise CostError(f"spend: cannot run {script} ({e})") from None
    if out.returncode != 0:
        last = (out.stderr.strip().splitlines() or [f"exit {out.returncode}"])[-1]
        raise CostError(f"spend: {script} --records failed: {last} (pin "
                        f"{PIN['commit'][:12]})")
    records, unpriced, lines, bad, warnings = [], {}, [], 0, []
    for line in out.stdout.split("\n"):
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            rec = None
        if not isinstance(rec, dict):
            bad += 1
            continue
        if "v" not in rec:  # not a record at all: dropped and counted, like any invalid one
            bad += 1
            continue
        if rec.get("v") != 1:
            raise CostError(f"spend: {script} printed record version {rec.get('v')!r}; "
                            f"gauge reads version 1 (pin {PIN['commit'][:12]})")
        if rec.get("kind") == "unpriced":
            unpriced.setdefault(rec.get("host") or "unknown", []).append(rec.get("session"))
            lines.append(rec)
            continue
        rec = normalize(rec)
        if problem(rec):
            bad += 1
            continue
        records.append(rec)
    if bad:
        warnings.append(f"spend: dropped {bad} record(s) that are not spend-record v1")
    return {"records": records, "not_yet_priced": unpriced, "unpriced": lines,
            "warnings": warnings}

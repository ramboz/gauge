"""servo adapter: the run ledger and the Stop-hook gate logs. Read-only.

The ledger is read as a file: servo's code is never imported or run, and `reconcile`
(which appends) is never called.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path


def _number(value):
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) \
        else None


def ledger_path(repo):
    """$SERVO_LEDGER, else <git common dir>/servo/ledger.jsonl of the project, else (not a
    git repository) <project>/.servo/ledger.jsonl, as servo itself does."""
    env = os.environ.get("SERVO_LEDGER")
    if env:
        return Path(env).expanduser()
    try:
        out = subprocess.run(["git", "-C", str(repo), "rev-parse", "--git-common-dir"],
                             capture_output=True, text=True)
    except OSError:
        return None
    if out.returncode != 0 or not out.stdout.strip():
        return Path(repo) / ".servo" / "ledger.jsonl"  # servo's own fallback outside git
    common = Path(out.stdout.strip())
    if not common.is_absolute():
        common = Path(repo) / common
    return common / "servo" / "ledger.jsonl"


def _lines(path: Path, label: str, warnings: list) -> list:
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return []
    rows, bad = [], 0
    for line in text.split("\n"):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except ValueError:
            row = None
        if isinstance(row, dict):
            rows.append(row)
        else:
            bad += 1
    if bad:
        warnings.append(f"servo: {label}: skipped {bad} unreadable line(s)")
    return rows


def fold(entries: list) -> dict:
    """run_id -> {run_id, at, goal, host, unit, reserved, session_ids, observed, end,
    settled}. Entries for a run with no `launch` are ignored, as servo does."""
    runs = {}
    for e in entries:
        rid, kind = e.get("run_id"), e.get("kind")
        if kind == "launch" and isinstance(rid, str) and rid:
            runs[rid] = {"run_id": rid, "at": e.get("at"), "goal": e.get("goal"),
                         "host": e.get("host"), "unit": e.get("unit"),
                         "reserved": _number(e.get("reserved")), "session_ids": [],
                         "observed": None, "end": None, "settled": None}
            continue
        run = runs.get(rid)
        if run is None:
            continue
        if kind == "observe":
            spent = _number(e.get("spent"))
            if spent is not None:
                run["observed"] = max(run["observed"] or 0.0, spent)
            sid = e.get("session_id")
            if isinstance(sid, str) and sid and sid not in run["session_ids"]:
                run["session_ids"].append(sid)
            if e.get("decision") not in (None, "block"):
                run["end"] = e["decision"]
        elif kind == "settle":
            spent = _number(e.get("spent"))
            if spent is not None:
                run["settled"] = spent
    return runs


def gate_logs(repo, warnings: list) -> dict:
    """session id -> {turns, last_decision} from .servo/runs/<session>.jsonl."""
    folder = Path(repo) / ".servo" / "runs"
    out = {}
    if not folder.is_dir():
        return out
    for f in sorted(folder.glob("*.jsonl")):
        rows = _lines(f, f".servo/runs/{f.name}", warnings)
        out[f.stem] = {"turns": len(rows),
                       "last_decision": rows[-1].get("decision") if rows else None}
    return out


def read(repo) -> dict:
    """{"runs": {run_id: run}, "gates": {session: gate}, "warnings": [...]}"""
    warnings: list = []
    path = ledger_path(repo)
    entries = _lines(path, "ledger", warnings) if path else []
    return {"runs": fold(entries), "gates": gate_logs(repo, warnings), "warnings": warnings}

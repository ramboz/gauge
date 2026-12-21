"""`gauge statusline` (spec 022-01): one line of release health for Claude Code's
statusline. It reads Claude Code's statusline JSON on stdin, finds the registered project
and the release being worked on, and prints progress, forecast and RAG, and spend. It is
computed live, from a window that starts at the release's start, capped at WINDOW_DAYS.
It is read-only, never prints a traceback, and prints nothing when it has no line."""

from __future__ import annotations

import json
import os
import subprocess
from datetime import date, datetime, timedelta, timezone

from gauge import history, jig, registry, shaper, spend
from gauge.forecast import forecast
from gauge.rollup import HOSTS, amount
from gauge.status import OPEN, _spend

WINDOW_DAYS = 90  # owner, 2026-12-21
DOT = {"green": "🟢", "amber": "🟡", "red": "🔴", "gray": "⚪"}


def _folder(payload):
    if not isinstance(payload, dict):
        return None
    ws = payload.get("workspace")
    for value in ((ws.get("project_dir") if isinstance(ws, dict) else None),
                  payload.get("cwd")):
        if isinstance(value, str) and value.strip():
            return value
    return None


def _branch_folder(payload, folder, project):
    """Where the session works: its cwd (maybe a worktree) when that is inside the
    project, else the folder the project was found from."""
    cwd = payload.get("cwd")
    inside = isinstance(cwd, str) and registry.project_for([project], cwd) is not None
    return cwd if inside else folder


def _spend_safe(since):
    """status._spend, but any failure is unknown spend (AC 6), not a blank line."""
    try:
        return _spend([], since=since)
    except Exception:  # noqa: BLE001 - a jig, servo or hopper read error elsewhere
        return None, None, None


def _git(folder, *args):
    try:
        out = subprocess.run(["git", "-C", folder, *args], capture_output=True, text=True)
    except OSError:
        return ""
    return out.stdout.strip() if out.returncode == 0 else ""


def _money(cells) -> str:
    if cells is None:
        return "spend ?"
    parts = [f"{h} {amount(cells[h]['amount'], cells[h]['unit'])}" for h in HOSTS
             if h in cells]
    return " + ".join(parts) or "no spend"


def _rag(colour) -> str:
    if not colour:
        return "—"
    return colour if os.environ.get("NO_COLOR") else DOT.get(colour, colour)


def _release(folder, slices, releases):
    """The slug of the release being worked on, or None (AC 2)."""
    claim = spend.CLAIM.fullmatch(_git(folder, "rev-parse", "--abbrev-ref", "HEAD"))
    if claim:
        found = next((s["release"] for s in slices if s["id"] == claim.group(1)), None)
        if found:
            return found
    open_ = [slug for slug, status in releases.items()
             if status in OPEN and any(s["release"] == slug for s in slices)]
    return open_[0] if len(open_) == 1 else None


def build(text: str, today=None) -> str:
    """The line for this statusline JSON, or "" (no newline)."""
    try:
        payload = json.loads(text)
    except ValueError:
        return ""
    folder = _folder(payload)
    if not folder:
        return ""
    try:
        project = registry.project_for(registry.load(), folder)
    except registry.RegistryError:
        return ""
    if project is None:
        return ""
    today = today or datetime.now(timezone.utc).date()
    start = today - timedelta(days=WINDOW_DAYS)
    path = project["path"]
    j, sh = jig.read(path), shaper.read(path)
    plans = {r["slug"]: r["status"] for r in sh["releases"]}
    for s in j["specs"]:
        if s["release"]:
            plans.setdefault(s["release"], "unknown")
    now = datetime(today.year, today.month, today.day, 23, 59, 59, tzinfo=timezone.utc)
    cutoff = (now - timedelta(days=WINDOW_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    slug = _release(_branch_folder(payload, folder, project), j["slices"], plans)
    if slug is None:
        cut = bool(_git(path, "rev-list", "-1", f"--before={cutoff}", "HEAD"))
        _, by_project, _ = _spend_safe(start.isoformat())
        cells = None if by_project is None else by_project.get(project["id"], {})
        return (f"gauge · {project['id']} · {_money(cells)}"
                + (f" · {WINDOW_DAYS}d" if cut else ""))
    series = history.series(path, WINDOW_DAYS, now=now)["series"].get(slug, [])
    cut = bool(series) and series[0]["at"] == cutoff  # seeded: it existed before the window
    # spend starts at the later of the release's first link and the window's start
    since = start.isoformat() if cut or not series else series[0]["at"][:10]
    by_release, _, _ = _spend_safe(since)
    fc = forecast(series, project["deadline"], project["appetiteWindow"], today,
                  status=plans[slug])
    slices = [s for s in j["slices"] if s["release"] == slug]
    done = sum(1 for s in slices if s["status"] == "done")
    cells = None if by_release is None else by_release.get(project["id"], {}).get(slug, {})
    return (f"gauge · {slug} {done}/{len(slices)} · {_rag(fc['rag'])} {fc['forecast']} · "
            f"{_money(cells)}" + (f" · {WINDOW_DAYS}d" if cut else ""))


def main(stdin, today=None) -> str:
    """build(), but any failure is an empty line: a statusline never shows a traceback."""
    try:
        return build(stdin.read(), today if isinstance(today, date) else None)
    except Exception:  # noqa: BLE001 - AC 8: never a traceback in the statusline
        return ""

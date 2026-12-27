"""`gauge statusline` (spec 022-01): one line of release health for Claude Code's
statusline. It reads Claude Code's statusline JSON on stdin, finds the registered project
and the release being worked on, and prints progress, forecast and RAG, and spend. It is
computed from a window that starts at the release's start, capped at WINDOW_DAYS. It
never prints a traceback, and prints nothing when it has no line.

Spec 024: the line is served from a cache in gauge's user cache folder and refreshed by a
detached background run once it is STALE_AFTER old, because computing it takes seconds
to minutes. gauge writes only there, never to a source repository or host log."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from gauge import history, jig, registry, report, shaper, spend
from gauge.forecast import forecast
from gauge.rollup import HOSTS, amount
from gauge.status import OPEN, _spend

WINDOW_DAYS = 90  # owner, 2026-12-21
STALE_AFTER = 15 * 60  # seconds; owner, 2026-12-22
LOCK_ABANDONED = 10 * 60  # seconds: an older refresh lock no longer blocks one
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
    without = " · without hopper" if report.not_counted(path, project["id"]) else ""
    slug = _release(_branch_folder(payload, folder, project), j["slices"], plans)
    if slug is None:
        cut = bool(_git(path, "rev-list", "-1", f"--before={cutoff}", "HEAD"))
        _, by_project, _ = _spend_safe(start.isoformat())
        cells = None if by_project is None else by_project.get(project["id"], {})
        return (f"gauge · {project['id']} · {_money(cells)}{without}"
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
            f"{_money(cells)}{without}" + (f" · {WINDOW_DAYS}d" if cut else ""))


def live(stdin, today=None) -> str:
    """build(), but any failure is an empty line: a statusline never shows a traceback."""
    try:
        return build(stdin.read(), today if isinstance(today, date) else None)
    except Exception:  # noqa: BLE001 - 022-01 AC 8: never a traceback in the statusline
        return ""


# --- spec 024: the cache ---------------------------------------------------------------

def cache_dir() -> Path:
    base = os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    return Path(base) / "gauge" / "statusline"


def cache_key(project_id: str, branch: str) -> str:
    return hashlib.sha256(f"{project_id}\0{branch}".encode()).hexdigest()[:24]


def _key_for(payload):
    """The cache key for this statusline JSON, the project's id, or (None, None)."""
    folder = _folder(payload)
    if not folder:
        return None, None
    try:
        project = registry.project_for(registry.load(), folder)
    except registry.RegistryError:
        return None, None
    if project is None:
        return None, None
    branch = _git(_branch_folder(payload, folder, project), "rev-parse", "--abbrev-ref",
                  "HEAD")
    return cache_key(project["id"], branch), project["id"]


def _age(seconds: float) -> str:
    minutes = int(seconds // 60)
    if minutes < 60:
        return f"{minutes}m"
    if minutes < 48 * 60:
        return f"{minutes // 60}h"
    return f"{minutes // (24 * 60)}d"


def _locked(path: Path) -> bool:
    try:
        return time.time() - path.stat().st_mtime < LOCK_ABANDONED
    except OSError:
        return False


def _spawn(text: str, today) -> None:
    """Start a refresh detached from this process, so cancelling the statusline doesn't
    stop it (AC 5)."""
    entry = Path(__file__).resolve().parent.parent / "bin" / "gauge"
    cmd = [sys.executable, str(entry), "statusline", "--refresh", text]
    if isinstance(today, date):
        cmd += ["--today", today.isoformat()]
    subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True)


def main(stdin, today=None) -> str:
    """The cached line, with its age once stale; starts a refresh when stale or missing."""
    try:
        text = stdin.read()
        payload = json.loads(text)
        if not isinstance(payload, dict):
            return ""
        key, pid = _key_for(payload)
        if key is None:
            return ""
        path = cache_dir() / f"{key}.json"
        try:
            data = json.loads(path.read_text())
            line, at = data["line"], float(data["at"])
            if not isinstance(line, str):
                raise TypeError(line)
        except (OSError, ValueError, KeyError, TypeError):
            line = at = None
        age = None if at is None else max(0.0, time.time() - at)
        if age is not None and age < STALE_AFTER:
            return line
        if not _locked(path.with_suffix(".lock")):
            try:
                _spawn(text, today)
            except Exception:  # noqa: BLE001 - still show what we have
                pass
        return f"gauge · {pid} · …" if line is None else f"{line} · {_age(age)}"
    except Exception:  # noqa: BLE001 - never a traceback in the statusline
        return ""


def _take(lock: Path, token: str) -> bool:
    """Take the refresh lock, or take over an abandoned one. Only one process wins."""
    if lock.exists():
        if _locked(lock):
            return False
        aside = lock.with_name(f"{lock.name}.{token}.stale")
        try:
            os.rename(lock, aside)  # atomic: of two takers, one moves it
        except OSError:
            return False
        if _locked(aside):  # another refresh took it just before us: give it back
            try:
                os.rename(aside, lock)
            except OSError:
                pass
            return False
        try:
            aside.unlink()
        except OSError:
            pass
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except OSError:
        return False
    with os.fdopen(fd, "w") as f:
        f.write(token)
    return True


def refresh(text: str, today=None) -> None:
    """Compute the line and replace the cached one atomically. Silent; a failure keeps the
    previous line (AC 7) and leaves the lock, so the next try waits LOCK_ABANDONED instead
    of running after every message. Only one refresh per key runs at a time (AC 6)."""
    token = f"{os.getpid()}-{time.time_ns()}"
    try:
        payload = json.loads(text)
        key, _ = _key_for(payload) if isinstance(payload, dict) else (None, None)
        if key is None:
            return
        folder = cache_dir()
        folder.mkdir(parents=True, exist_ok=True)
        lock = folder / f"{key}.lock"
        if not _take(lock, token):
            return
    except Exception:  # noqa: BLE001
        return
    for stale in folder.glob("*.tmp"):  # left by refreshes that crashed mid-write
        try:
            if time.time() - stale.stat().st_mtime > LOCK_ABANDONED:
                stale.unlink()
        except OSError:
            pass
    tmp = folder / f"{key}.{token}.tmp"
    done = False
    try:
        line = build(text, today if isinstance(today, date) else None)
        if line:
            tmp.write_text(json.dumps({"line": line, "at": time.time()}))
            os.replace(tmp, folder / f"{key}.json")
        done = True
    except Exception:  # noqa: BLE001 - AC 7: keep the previous line, say nothing
        pass
    finally:
        try:
            tmp.unlink()
        except OSError:
            pass
        try:
            ours = lock.read_text() == token
        except OSError:
            ours = False
        if ours:
            if done:
                lock.unlink()
            else:
                os.utime(lock)  # back off from now

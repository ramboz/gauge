"""The project registry: which projects gauge reads, where they live, and their curated
targets. It lives outside every source repo and gauge never writes it."""

from __future__ import annotations

import json
import os
import re
from datetime import date
from pathlib import Path

HOME_CONFIG = "~/.config/gauge/config.json"
EXAMPLE = """{"version": 1, "projects": [
  {"id": "owner/name", "path": "~/code/name", "deadline": "2027-01-31"}
]}"""
PROJECT_ID = re.compile(r"^[^/\s]+/[^/\s]+$")
TARGETS = ("deadline", "appetiteWindow")


class RegistryError(Exception):
    """A registry gauge cannot use; the CLI prints it and exits 2."""


def config_path() -> Path:
    env = os.environ.get("GAUGE_CONFIG")
    return Path(env).expanduser() if env else Path(HOME_CONFIG).expanduser()


def _target(value, pid: str, key: str):
    if value is None or value == "unknown":
        return value
    try:
        if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            date.fromisoformat(value)
            return value
    except ValueError:
        pass
    raise RegistryError(f"registry: project {pid}: {key} must be YYYY-MM-DD or 'unknown', "
                        f"got {value!r}")


def load() -> list:
    """The registered projects, validated, with `~` expanded. Raises RegistryError."""
    path = config_path()
    if not path.is_file():
        raise RegistryError(
            f"registry: no project registry at {path}.\n"
            f"gauge reads $GAUGE_CONFIG, else {HOME_CONFIG}. A minimal one:\n{EXAMPLE}")
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError) as e:
        raise RegistryError(f"registry: cannot read {path}: {e}") from None
    if not isinstance(data, dict) or data.get("version") != 1:
        raise RegistryError(f"registry: {path}: expected \"version\": 1")
    entries = data.get("projects")
    if not isinstance(entries, list):
        raise RegistryError(f"registry: {path}: expected a \"projects\" list")
    out, ids, paths = [], set(), set()
    for n, e in enumerate(entries, 1):
        if not isinstance(e, dict):
            raise RegistryError(f"registry: project entry {n} is not an object")
        pid = e.get("id")
        if not isinstance(pid, str) or not PROJECT_ID.match(pid):
            raise RegistryError(f"registry: project id {pid!r} is not owner/name")
        raw = e.get("path")
        if not isinstance(raw, str) or not raw.strip():
            raise RegistryError(f"registry: project {pid}: missing path")
        folder = os.path.normpath(os.path.expanduser(raw))
        if not os.path.isabs(folder):
            raise RegistryError(f"registry: project {pid}: path {raw!r} must be absolute "
                                "or start with ~")
        if pid in ids:
            raise RegistryError(f"registry: duplicate project id {pid}")
        if folder in paths:
            raise RegistryError(f"registry: project {pid}: path {folder} is already registered")
        ids.add(pid)
        paths.add(folder)
        out.append({"id": pid, "path": folder,
                    **{k: _target(e.get(k), pid, k) for k in TARGETS}})
    return out


def project_for(projects: list, path):
    """The project whose folder contains `path` (longest match), or None."""
    if not path:
        return None
    target = os.path.normpath(os.path.expanduser(str(path)))
    best = None
    for p in projects:
        root = p["path"]
        if target == root or target.startswith(root.rstrip(os.sep) + os.sep):
            if best is None or len(root) > len(best["path"]):
                best = p
    return best

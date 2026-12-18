"""`gauge spend`: join host spend with jig, servo and hopper, then roll it up (spec 019).

Join precedence for spec and slice (ADR-0022), strongest first:
tag > run > branch > trailer > file > request > none. cost.py fills tag, trailer, file and
request; gauge adds run (a servo run's session) and branch (a hopper claim branch).
Release is set only from the spec's own `release:`.
"""

from __future__ import annotations

import re

from gauge import cost, hopper, jig, registry, servo

ORDER = ("tag", "run", "branch", "trailer", "file", "request", "none")
SLICE = re.compile(r"\d{3}-\d{2}")
CLAIM = re.compile(r"hopper/(\d{3}-\d{2})")
PROJECT = re.compile(r"[^/\s]+/[^/\s]+")


def _weaker(source, than: str) -> bool:
    rank = ORDER.index(source) if source in ORDER else len(ORDER)
    return rank > ORDER.index(than)


def _sources(projects: list, warnings: list):
    """Per project: spec -> release; and across projects: session -> (run_id, slice,
    launched by hopper)."""
    releases, runs = {}, {}
    for p in projects:
        j = jig.read(p["path"])
        warnings.extend(j["warnings"])
        releases[p["id"]] = {s["id"][:3]: s["release"] for s in j["specs"]
                             if re.match(r"\d{3}-", str(s.get("id") or ""))}
        sv = servo.read(p["path"])
        warnings.extend(sv["warnings"])
        hp = hopper.read(p["path"], remote=False)
        warnings.extend(hp["warnings"])
        launched = {x["run_id"]: x["slice"] for x in hp["passes"]
                    if x.get("run_id") and x.get("outcome") == "launched"}
        for rid, run in sv["runs"].items():
            goal = run.get("goal")
            target = goal if isinstance(goal, str) and SLICE.fullmatch(goal) \
                else launched.get(rid)
            target = target if isinstance(target, str) and SLICE.fullmatch(target) else None
            for sid in run["session_ids"]:
                runs[sid] = (rid, target, rid in launched)
    return releases, runs


def join(rec: dict, projects: list, releases: dict, runs: dict) -> dict:
    r = dict(rec)
    if not (isinstance(r.get("project"), str) and PROJECT.fullmatch(r["project"])):
        found = registry.project_for(projects, r.get("cwd"))
        r["project"] = found["id"] if found else None
    run = runs.get(r.get("session"))
    claim = CLAIM.fullmatch(r.get("branch") or "")
    if run:
        r["run_id"] = run[0]
        if run[1] and _weaker(r.get("item_source"), "run"):
            r["slice"], r["item_source"] = run[1], "run"
        if run[2] and r.get("activity_source") in ("guess", "none"):
            r["activity"], r["activity_source"] = "implement", "run"
    if not (run and run[1]) and claim and _weaker(r.get("item_source"), "branch"):
        r["slice"], r["item_source"] = claim.group(1), "branch"
    if r.get("slice"):
        r["spec"] = r["slice"][:3]
    r["release"] = releases.get(r["project"], {}).get(r.get("spec")) if r.get("spec") else None
    return r


def collect(since=None, host=None) -> dict:
    """{"records", "not_yet_priced", "unpriced": [{host, session, project}], "warnings"}.
    Raises RegistryError or CostError."""
    projects = registry.load()
    got = cost.run(since=since, host=host)
    warnings = list(got["warnings"])
    releases, runs = _sources(projects, warnings)
    records = [join(r, projects, releases, runs) for r in got["records"]]
    unpriced = []
    for u in got.get("unpriced", []):
        project = u.get("project")
        if not (isinstance(project, str) and PROJECT.fullmatch(project)):
            found = registry.project_for(projects, u.get("cwd"))
            project = found["id"] if found else None
        unpriced.append({"host": u.get("host"), "session": u.get("session"),
                         "project": project})
    return {"records": records, "not_yet_priced": got["not_yet_priced"],
            "unpriced": unpriced, "warnings": warnings}


def pending(unpriced: list, project=None) -> dict:
    """host -> distinct sessions not yet priced, optionally for one project."""
    out: dict = {}
    for u in unpriced:
        if project is None or u["project"] == project:
            sessions = out.setdefault(u["host"], [])
            if u["session"] not in sessions:
                sessions.append(u["session"])
    return out

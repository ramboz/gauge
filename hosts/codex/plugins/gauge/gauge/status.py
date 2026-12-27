"""`gauge status` (spec 020-04): per project, its releases with progress, forecast, RAG
and spend; then the cross-project attention queue. Read-only."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone

from gauge import attention, cost, history, hopper, jig, registry, report, servo, shaper, spend
from gauge.forecast import RAG, forecast, scope_change
from gauge.rollup import HOSTS, amount

OPEN = ("candidate", "committed", "shipping", "unknown")
GO_ON = ("Nothing open in the release plans. What hopper built, what waits for you and what is "
         "stuck: `gauge report`, in the project's folder.")


class _NotCounted(str):
    """A warning that hopper's cost isn't counted (spec 026-04). `markdown` looks for it, and
    in JSON it is a warning like any other."""


def _newest_reviews(trailers: dict) -> dict:
    """slice -> verdict of the newest Jig-Review covering it ("pass" or "fail")."""
    out = {}
    for commit in trailers.values():  # newest first, as git log lists them
        for review in commit["reviews"]:
            for sid in review["covers"]:
                out.setdefault(sid, "pass" if review["verdict"] == "pass" else "fail")
    return out


def _spend(warnings: list, since=None):
    """(project -> release -> host -> {unit, amount}, project -> host -> {...},
    unpriced lines) or Nones."""
    try:
        got = spend.collect(since=since)
    except cost.CostError as e:
        warnings.append(f"{e}; spend shown as unknown")
        return None, None, None
    warnings.extend(got["warnings"])
    by_release = defaultdict(lambda: defaultdict(dict))
    by_project = defaultdict(dict)
    for r in got["records"]:
        for bucket in (by_release[r["project"]].setdefault(r["release"], {}),
                       by_project[r["project"]]):
            cell = bucket.setdefault(r["host"], {"unit": r["unit"], "amount": 0.0})
            cell["amount"] = round(cell["amount"] + r["amount"], 10)
    return by_release, by_project, got["unpriced"]


def build(project=None, history_days=120, today=None, since=None) -> dict:
    """{"v": 1, "projects", "attention", "warnings"}. Raises RegistryError."""
    projects = registry.load()
    warnings: list = []
    if project:
        projects = [p for p in projects if p["id"] == project]
        if not projects:
            warnings.append(f"status: project {project} is not in the registry")
    today = today or datetime.now(timezone.utc).date()
    spend_rel, spend_proj, unpriced = _spend(warnings, since) if projects else ({}, {}, [])
    out, queue_in = [], []
    for p in projects:
        path = p["path"]
        j, sh = jig.read(path), shaper.read(path)
        hist = history.series(path, history_days,
                              now=datetime(today.year, today.month, today.day, 23, 59, 59,
                                           tzinfo=timezone.utc))
        sv, hp = servo.read(path), hopper.read(path, remote=False)
        reviews = _newest_reviews(jig.trailers(path))
        # tie a run to its slice as the spend join does: its goal, else hopper's pass
        launched = hopper.launched(hp["passes"])
        runs = [dict(r, goal=r["goal"] if spend.SLICE.fullmatch(str(r.get("goal") or ""))
                     else launched.get(r["run_id"], r.get("goal")))
                for r in sv["runs"].values()]
        dangling = shaper.dangling(j["specs"], sh["releases"])
        warnings += [f"{p['id']}: {w}" for w in j["warnings"] + sh["warnings"]
                     + hist["warnings"] + sv["warnings"] + hp["warnings"] + dangling]
        plans = {r["slug"]: r for r in sh["releases"]}
        linked = sorted({s["release"] for s in j["specs"] if s["release"]} - set(plans))
        releases = []
        for slug in sorted(plans) + linked:
            plan = plans.get(slug)
            status = plan["status"] if plan else "unknown"
            slices = [s for s in j["slices"] if s["release"] == slug]
            done = sum(1 for s in slices if s["status"] == "done")
            series = hist["series"].get(slug, [])
            fc = forecast(series, p["deadline"], p["appetiteWindow"], today, status=status)
            rel = {"slug": slug, "title": plan["title"] if plan else None, "status": status,
                   "plan": bool(plan),
                   "progress": {"done": done, "total": len(slices),
                                "pct": round(100 * done / len(slices)) if slices else None,
                                "scope_change": scope_change(series, today)},
                   **fc,
                   "spend": None if spend_rel is None
                   else spend_rel.get(p["id"], {}).get(slug, {})}
            releases.append(rel)
            if status in OPEN:
                queue_in.append({"project": p["id"], "release": slug, "forecast": fc,
                                 "slices": [s["id"] for s in slices],
                                 "runs": runs, "reviews": reviews,
                                 "dangling": not plan, "passes": hp["passes"]})
        entry = {"id": p["id"], "releases": releases,
                 "specs": len(j["specs"]), "slices": len(j["slices"]),
                 "spend": None if spend_proj is None else spend_proj.get(p["id"], {}),
                 "not_yet_priced": None if unpriced is None else
                 {h: len(s) for h, s in spend.pending(unpriced, p["id"]).items()}}
        if not plans:
            entry["forecast"] = {"forecast": "unknown", "reason": "no-release-plan",
                                 "rag": RAG["unknown"]}
        out.append(entry)
    lines = (report.not_counted(p["path"], p["id"]) for p in projects)
    warnings += [_NotCounted(line) for line in lines if line]
    return {"v": 1, "projects": out, "attention": attention.queue(queue_in, today),
            "warnings": list(dict.fromkeys(warnings))}


def _money(cells) -> str:
    if cells is None:
        return "unknown"
    parts = [f"{h} {amount(cells[h]['amount'], cells[h]['unit'])}" for h in HOSTS
             if h in cells]
    return " · ".join(parts) or "none recorded"


def markdown(data: dict) -> str:
    out = ["# gauge status", ""]
    for p in data["projects"]:
        out += [f"## {p['id']}", ""]
        if "forecast" in p:
            out += [f"No shaper release plans: {p['specs']} specs, {p['slices']} slices; "
                    "forecast: unknown (no-release-plan).", ""]
        if p["releases"]:
            out += ["| release | title | status | progress | forecast | RAG | spend |",
                    "|---|---|---|---|---|---|---|"]
            for r in p["releases"]:
                pr = r["progress"]
                pct = f" ({pr['pct']}%)" if pr["pct"] is not None else ""
                if pr.get("scope_change"):
                    pct += f", scope {pr['scope_change']:+d}"
                fc = r["forecast"] + (f" ({r['reason']})" if r["reason"] else "")
                title = (r["title"] or "(no plan file)").replace("|", "\\|")
                out.append(f"| {r['slug']} | {title} | {r['status']} | "
                           f"{pr['done']}/{pr['total']}{pct} | {fc} | {r['rag'] or '—'} | "
                           f"{_money(r['spend'])} |")
            out.append("")
        pending = ", ".join(f"{h} {n}" for h, n in sorted((p["not_yet_priced"] or {}).items()))
        out += [f"Project spend: {_money(p['spend'])}"
                + (f"; sessions not yet priced: {pending}" if pending else "") + ".", ""]
    out += ["## Attention", ""]
    if not data["attention"]:
        hopper_ran = any(isinstance(w, _NotCounted) for w in data["warnings"])
        out.append(GO_ON if hopper_ran else "Nothing open.")
    for n, a in enumerate(data["attention"], 1):
        why = "; ".join(f"{x['source']}: {x['reason']}" if x["source"] else x["reason"]
                        for x in a["reasons"])
        out.append(f"{n}. tier {a['tier']} · {a['project']} · {a['release']}: {why}")
    if data["warnings"]:
        out += ["", "## Warnings", ""] + [f"- {w}" for w in data["warnings"]]
    return "\n".join(out).rstrip("\n") + "\n"


"""`gauge report`: what hopper built, what waits for the owner, what is stuck, and what it cost.

hopper's log has the tries, costs and reasons. GitHub, asked through `gh`, says what became of
each pull request, and counts where the two differ (ADR-0025). Both are only read.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

GH, LIMIT = "gh", 200
FIELDS = ("number,url,title,state,isDraft,isCrossRepository,headRefName,labels,createdAt,"
          "closedAt,mergedAt,mergedBy,statusCheckRollup")
# The kinds of line in hopper's log that move a slice on, and where one is that isn't finished.
STEPS = {"claim": "claimed, no try yet", "lost": "claimed by another computer",
         "start": "try {n} has ended, and nothing more is logged", "failed": "try {n} has failed",
         "taken": "try {n} is built, and not pushed yet", "pr": "waits for the check `servo`",
         "checked": "waits for the review", "reviewed": "both checks have passed, not finished yet",
         "ready": "", "stopped": "", "stuck": "", "merged": ""}
CHECKS = {"SUCCESS": "passed", "FAILURE": "failed", "ERROR": "failed", "EXPECTED": "pending"}
HEADINGS = (("Merged", ("merged",)), ("Waiting for you", ("waiting",)),
            ("Stuck", ("stuck", "held_up")), ("Not finished", ("open",)),
            ("Closed without merging", ("closed",)))
JOBS = {"worker": "builder", "review": "review"}


class ReportError(Exception):
    """There is nothing to report from; the CLI prints why and exits 2."""


def _usd(value):
    return value if type(value) in (int, float) and 0 <= value < float("inf") else None


def _time(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone()


def read_log(path):
    """The lines of hopper's log, how many can't be read, and those of an unknown kind."""
    events, torn, strange = [], 0, []
    for line in path.read_text(encoding="utf-8", errors="replace").split("\n"):
        if not line.strip():
            continue
        try:
            e = json.loads(line)
            e["at"], what = _time(e["time"]), e["what"]
            needed = [e["slice"], what] + ([e["run"]] if what in ("start", "end") else [])
            if not all(isinstance(x, str) for x in needed):
                raise ValueError(line)
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError):
            torn += 1
            continue
        (events if what in STEPS or what in ("end", "waits") else strange).append(e)
    return events, torn, strange


def read_slices(events):
    """slice -> its runs, and where it is since its last claim."""
    slices = {}
    for e in events:
        what = e["what"]
        s = slices.setdefault(e["slice"], {"runs": {}, "step": None, "claimed": None, "n": "?",
                                           "pull": None, "pr": None, "reason": None})
        if what in ("claim", "lost"):
            s.update(claimed=e["at"] if what == "claim" else None, pull=None, pr=None)
        if what in ("start", "end"):
            run = s["runs"].setdefault(e["run"], {"at": e["at"]})
            run.update({k: e[k] for k in ("job", "cost", "cap", "until", "void", "try")
                        if e.get(k) is not None})
        if what == "start" and e.get("job") == "worker":
            s.update(before=s["step"], step=what, n=e.get("try") or "?", reason=None)
        elif what == "end" and e.get("void"):  # the worker never began
            s["step"] = s.get("before")
        elif what in STEPS and what != "start":
            s.update(step=what, reason=e.get("reason"))
            s.update({k: e[k] for k in ("pr", "pull") if e.get(k)})
        s.update(last=e, waits=(e.get("reason") or "no reason given") if what == "waits" else None)
    return slices


def _running(s, now):
    """The run that the slice's last line started, if its time isn't over yet."""
    run = s["runs"][s["last"]["run"]] if s["last"]["what"] == "start" else {}
    left = (_usd(run.get("until")) or 0) - now.timestamp()
    return run if 0 < left < 1e8 else None


def _spend(runs, torn=False):
    """What some runs cost. `usd` is the known part, and None if nothing of it is known."""
    known = [r["cost"] for r in runs if _usd(r.get("cost")) is not None]
    rest = [r for r in runs if _usd(r.get("cost")) is None]
    caps, running = [_usd(r.get("cap")) for r in rest], sum(r["running"] for r in rest)
    return {"usd": round(sum(known), 4) if known or not (rest or torn) else None,
            "complete": not (rest or torn), "runs": len(runs),
            "unknown_runs": len(rest) - running, "running": running,
            "cap_usd": None if None in caps or not caps else round(sum(caps), 4)}


def _costs(runs, torn=False):
    parts = {"builder": [], "review": [], "other": []}
    for r in runs:  # the job stands only in the start line, which may be torn
        parts[JOBS.get(str(r.get("job")), "other")].append(r)
    return {**{k: _spend(v) for k, v in parts.items() if v or k != "other"},
            "total": _spend(runs, torn)}


def _checks(rollup):
    found = {}
    for name, kind, label, key in (("servo", "CheckRun", "name", "conclusion"),
                                   ("servo-review", "StatusContext", "context", "state")):
        mine = [c for c in rollup or () if c["__typename"] == kind and c[label] == name]
        last = max(mine, key=lambda c: c.get("startedAt") or "", default={key: "NOT_RUN"})
        word = last.get(key) or "PENDING"
        found[name] = CHECKS.get(word, word.lower().replace("_", " "))
    return found


def read_github(folder, repo):
    """hopper's pull requests, or None and why they aren't known."""
    argv = [GH, "pr", "list", *(["-R", repo] if repo else []), "--state", "all",
            "--search", "head:hopper/", "--limit", str(LIMIT), "--json", FIELDS]
    env = dict(os.environ, GH_PROMPT_DISABLED="1", GH_NO_UPDATE_NOTIFIER="1")
    try:
        done = subprocess.run(argv, cwd=folder, env=env, stdin=subprocess.DEVNULL, timeout=60,
                              capture_output=True, encoding="utf-8", errors="replace")
    except (FileNotFoundError, PermissionError):
        return None, "`gh` isn't installed, or can't be started"
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, f"`gh` gave no answer ({type(e).__name__})"
    if done.returncode:
        return None, (done.stderr.strip() or f"`gh` failed with {done.returncode}").split("\n")[0]
    pulls = []
    try:
        for p in json.loads(done.stdout):
            branch = re.fullmatch(r"hopper/(\d+-\d+[a-z]?)", p["headRefName"])
            if not branch or p["isCrossRepository"]:
                continue
            ended = p["mergedAt"] or p["closedAt"]
            pulls.append({"slice": branch[1], "number": p["number"], "url": p["url"],
                          "title": p["title"], "state": p["state"], "draft": p["isDraft"],
                          "labels": {x["name"] for x in p["labels"]},
                          "created": _time(p["createdAt"]), "ended": ended and _time(ended),
                          "by": (p["mergedBy"] or {}).get("login"),
                          "checks": _checks(p["statusCheckRollup"])})
    except (ValueError, KeyError, TypeError, AttributeError):
        return None, "the answer of `gh` can't be read"
    return pulls, None


def _when(at):
    return f"{at.astimezone():%Y-%m-%d %H:%M}"


def _judge(slice_id, s, pull, decision, now):
    """The state of a slice, a few words on it, and what the owner can do."""
    step, on = s.get("step"), pull or {"state": None, "labels": (), "draft": True}
    if on["state"] == "MERGED" or not pull and step == "merged":
        who = "hopper" if step == "merged" else on["by"] or "somebody"
        when = _when(pull["ended"] if pull else s["last"]["at"])
        return "merged", "only a proposed decision, " * decision + f"by {who}, {when}", None
    if on["state"] == "CLOSED":
        return "closed", _when(pull["ended"]), None
    if decision:
        return ("waiting", "stopped at a decision",
                "accept the decision that it proposes, or refuse it")
    if "stuck" in on["labels"] or step == "stuck":
        return ("stuck", "both tries have failed", "take it over, or delete the branch "
                f"hopper/{slice_id} to have it tried again")
    if step == "ready" or not on["draft"]:
        green = not pull or set(pull["checks"].values()) == {"passed"}
        return ("waiting", "ready for review", "merge it or close it" if green else
                "look at it first: not every check has passed")
    if s.get("waits"):
        return "held_up", "held up, and the next `hopper run` tries again", None
    if not s:
        return "open", "a draft", None
    last, run = s["last"], _running(s, now)
    what = "the review" if last.get("job") == "review" else f"try {s['n']}"
    if run:
        until = datetime.fromtimestamp(run["until"], timezone.utc)
        return ("open", f"{what} runs since {_when(run['at'])}, until {_when(until)} at the "
                "latest, unless hopper was stopped", None)
    words = f"{what} was cut off" if last["what"] == "start" else STEPS.get(
        step, "the log says too little")
    return "open", f"{words.format(n=s['n'])}. Last line of the log: {_when(last['at'])}", None


def _row(slice_id, s, pull, since, now):
    decision = s.get("step") == "stopped" or bool(pull) and "decision" in pull["labels"]
    state, detail, todo = _judge(slice_id, s, pull, decision, now)
    running = _running(s, now) if s else None
    runs = [{**r, "running": r is running} for r in s.get("runs", {}).values()
            if not since or r["at"] >= since]
    by_hopper = state == "merged" and s.get("step") == "merged"
    ended = pull["ended"] if pull else s["last"]["at"] if by_hopper else None
    return {"slice": slice_id, "title": pull and pull["title"], "state": state,
            "state_from": "github" if pull else "log", "decision": decision, "detail": detail,
            "next": todo,
            "reason": s.get("waits") or s.get("reason"), "pr": pull["url"] if pull else s.get("pr"),
            "checks": pull and pull["checks"], "merged_by": pull and pull["by"],
            "merged_by_hopper": by_hopper,
            "merged_at": ended.isoformat() if ended and state == "merged" else None,
            "tries": sum(r.get("job") == "worker" and not r.get("void") for r in runs)
            if s else None, "cost": _costs(runs) if s else None}, runs, ended


def _git(folder, *args):
    try:
        done = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True)
    except OSError:
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def build(folder, since=None, now=None):
    now = now or datetime.now(timezone.utc)
    common = _git(folder, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if not common:
        raise ReportError("this folder isn't in a git repository")
    repo = re.search(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?/?$",
                     _git(folder, "remote", "get-url", "origin") or "")
    repo, notes = repo and repo[1], []
    pulls, why = read_github(folder, repo)
    if why:
        notes.append(f"GitHub: {why}. What was merged or closed since hopper ended isn't known")
    elif len(pulls) >= LIMIT:
        notes.append(f"GitHub: only the latest {LIMIT} pull requests were asked for")
    try:
        events, torn, strange = read_log(Path(common, "hopper", "log.jsonl"))
        log = True
    except OSError as e:
        missing = "there is no log of hopper on this computer" if isinstance(
            e, FileNotFoundError) else f"hopper's log can't be opened: {e.strerror}"
        if why:
            raise ReportError(f"{missing}, and GitHub doesn't answer: {why}") from None
        events, torn, strange, log = [], 0, [], False
        notes.append(f"{missing}, so tries and costs aren't known")
    if torn:
        notes.append(f"lines of the log that can't be read: {torn}. Tries and costs may be missing")
    kinds = dict(Counter(e["what"] for e in strange))
    if kinds:
        notes.append(f"lines of the log of a kind that gauge doesn't know: {len(strange)} "
                     f"({', '.join(kinds)})")
    slices, rows, runs = read_slices(events), [], []
    ids = {*slices, *(p["slice"] for p in pulls or ())}
    for slice_id in sorted(ids, key=lambda x: ([int(n) for n in re.findall(r"\d+", x)], x)):
        s = slices.get(slice_id, {})
        mine = [p for p in pulls or () if p["slice"] == slice_id and (
            not s.get("claimed") or p["created"] >= s["claimed"] or p["number"] == s["pull"])]
        pull = max(mine, key=lambda p: p["number"], default=None)
        row, its_runs, ended = _row(slice_id, s, pull, since, now)
        runs += its_runs
        latest = max(x for x in (s and s["last"]["at"], ended, pull and pull["created"]) if x)
        if since and row["state"] in ("merged", "closed") and latest < since:
            continue
        rows.append(row)
        if log and not s:
            notes.append(f"{slice_id}: not in this computer's log, so its tries and cost aren't "
                         "known")
        if pulls is not None and not pull and s["pull"]:
            notes.append(f"{slice_id}: GitHub doesn't show its pull request")
    lost = torn or any(e.get("cost") is not None for e in strange)
    return {"v": 1, "project": repo, "at": now.isoformat(), "since": since and since.isoformat(),
            "log": log, "github": pulls is not None, "slices": rows,
            "cost": _costs(runs, lost) if log else None,
            "unreadable_lines": torn, "unknown_kinds": kinds, "not_known": notes}


def _amount(c):
    words = "not known" if c["usd"] is None else f"${c['usd']:,.2f}"
    if c["usd"] is not None and not c["complete"]:
        words = f"at least {words}"
    open_ = [f"{c[k]} {what}" for k, what in (("unknown_runs", "without a known cost"),
                                              ("running", "still running")) if c[k]]
    if not open_:
        return words
    cap = "caps" if c["unknown_runs"] + c["running"] > 1 else "cap"
    cap = f"with no known {cap}" if c["cap_usd"] is None else \
        f"for which hopper counts the {cap} of ${c['cap_usd']:,.2f}"
    return f"{words} ({', '.join(open_)}, {cap})"


def _spent(cost, tries):
    parts = [f"tries: {tries}, {_amount(cost['builder'])}"]
    for key, name in (("review", "reviews"), ("other", "tries or reviews")):
        if cost.get(key, {}).get("runs"):
            parts.append(f"{name}: {cost[key]['runs']}, {_amount(cost[key])}")
    return "; ".join(parts)


def text(data):
    """The report for a terminal. Reasons and titles may hold what a worker wrote."""
    since = f" since {_when(_time(data['since']))}" if data["since"] else ""
    rows = data["slices"]
    out = [f"hopper in {data['project'] or 'this project'}, {_when(_time(data['at']))}"]
    for heading, states in HEADINGS:
        mine = [r for r in rows if r["state"] in states]
        out += ["", f"{heading}: {len(mine)}"] if mine else []
        for r in mine:
            title = (r["title"] or "").replace(f"({r['slice']})", "")
            alone = r["state_from"] == "log" and (r["pr"] or not data["github"])
            reason = "" if r["state"] == "merged" else "; ".join(
                x.strip() for x in str(r["reason"] or "").split("\n"))
            label = "note" if r["state"] == "waiting" else "why"
            checks = r["checks"] and r["state"] not in ("merged", "closed") and ", ".join(
                f"{k} {v}" for k, v in r["checks"].items())
            cost = "tries and cost not known" if r["cost"] is None else _spent(
                r["cost"], r["tries"]) if r["cost"]["total"]["runs"] else f"no run{since}"
            out.append(f"  {r['slice']}  {title}".rstrip())
            out += [f"      {line}" for line in (
                r["detail"] + (" (by the log alone)" if alone else ""),
                reason and f"{label}: {reason if len(reason) < 400 else reason[:400] + '…'}",
                checks, r["next"] and f"next: {r['next']}", cost, r["pr"]) if line]
    out += [] if rows else ["", f"Nothing from hopper{since}."]
    if data["cost"]:
        tries = sum(r["tries"] or 0 for r in rows)
        out += ["", f"Cost{since}: {_amount(data['cost']['total'])}",
                f"      {_spent(data['cost'], tries)}"]
    if data["not_known"]:
        out += ["", "Not known", *(f"  - {x}" for x in data["not_known"])]
    return "".join(re.sub(r"[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]", " ", line) + "\n"
                   for line in out)

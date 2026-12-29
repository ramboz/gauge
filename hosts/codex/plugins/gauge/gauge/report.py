"""`gauge report`: what hopper built, what waits for the owner, what is stuck, and what it cost.

hopper's log has the tries, costs and reasons. GitHub, asked through `gh`, says what became of
each pull request, and counts where the two differ (ADR-0025). Both are only read. The remarks of
servo's review are in the comments that `gh` gives, and `servo.json` says whose count (spec 028).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

GH, LIMIT = "gh", 200
FIELDS = ("number,url,title,state,isDraft,isCrossRepository,headRefName,labels,createdAt,"
          "closedAt,mergedAt,mergedBy,statusCheckRollup,comments,baseRefName")
ROLLUP = 100  # `gh` gets no more checks than this of a pull request
COMMENTS = 100  # nor more comments, and those are the first ones
MARK = "<!-- servo-review "
NO_START = (None, "", "0001-01-01T00:00:00Z")
FINE = ("SUCCESS", "SKIPPED", "NEUTRAL")
# servo's two checks: the key in `--json`, which is the old name too, the new name (servo's
# decision 0057), the kind of check, and where GitHub's answer has its name and its result.
SERVO = (("servo", "servo-tests-and-rules", "CheckRun", "name", "conclusion"),
         ("servo-review", "servo-code-review", "StatusContext", "context", "state"))
# The kinds of line in hopper's log that move a slice on, and where one is that isn't finished.
STEPS = {"claim": "claimed, no try yet", "lost": "",
         "start": "try {n} has ended, and nothing more is logged", "failed": "try {n} has failed",
         "taken": "try {n} is built, and not pushed yet", "pr": "waits for the check `servo`",
         "checked": "waits for the review", "reviewed": "both checks have passed, not finished yet",
         "ready": "", "stopped": "a draft that hopper is done with",
         "stuck": "a draft that hopper is done with", "merged": "",
         "closed": "a draft that hopper is done with"}
CHECKS = {"SUCCESS": "passed", "FAILURE": "failed", "ERROR": "no verdict", "EXPECTED": "pending"}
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
            known = what in STEPS or what in ("end", "waits", "ended")
            needed = [what, *([e["slice"]] if known and what != "ended" else ()),
                      *([e["run"]] if what in ("start", "end") else ())]
            if not all(isinstance(x, str) for x in needed):
                raise ValueError(line)
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError):
            torn += 1
            continue
        (events if known else strange).append(e)
    return events, torn, strange


def read_slices(events):
    """slice -> its runs, and where it is since its last claim."""
    slices = {}
    for e in events:
        what = e["what"]
        if what == "ended":  # it is about a whole run
            continue
        s = slices.setdefault(e["slice"], {"runs": {}, "step": None, "claimed": None, "n": "?",
                                           "pull": None, "pr": None, "reason": None})
        if what in ("claim", "lost"):
            s.update(claimed=e["at"] if what == "claim" else s["claimed"], pull=None, pr=None)
        if what in ("start", "end"):
            run = s["runs"].setdefault(e["run"], {"at": e["at"]})
            run.update({k: e[k] for k in ("job", "cost", "cap", "until", "void", "try")
                        if e.get(k) is not None})
        if what == "start" and e.get("job") == "worker":
            s.update(before={k: s[k] for k in ("step", "n", "reason")})
            s.update(step=what, n=e.get("try") or "?", reason=None)
        elif what == "end" and e.get("void"):  # the worker never began
            s.update(s.get("before", {}))
        elif what in STEPS and what != "start":
            s.update(reviewed=s["step"] == "reviewed", step=what, reason=e.get("reason"))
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
    return {**{k: _spend(v, torn) for k, v in parts.items() if v or k != "other"},
            "total": _spend(runs, torn)}


def _others(rollup):
    """The checks besides servo's two that aren't fine, the newest of each (spec 026-05)."""
    newest = {}
    for c in rollup:
        kind = c["__typename"]
        if kind not in ("CheckRun", "StatusContext"):
            raise ValueError(f"a check of an unknown kind: {kind}")
        run = kind == "CheckRun"
        name = c["name" if run else "context"]
        if name in SERVO[not run][:2]:
            continue
        key, start = (kind, name, c.get("workflowName")), c.get("startedAt")
        age = (run and c.get("status") != "COMPLETED" and start in NO_START, start or "")
        if key not in newest or age > newest[key][0]:
            newest[key] = age, c
    found = []
    for (kind, name, workflow), (_, c) in newest.items():
        if kind == "CheckRun":
            word = c["conclusion"] if c["status"] == "COMPLETED" else "PENDING"
        else:
            word = c["state"]
        if word not in FINE:
            word = str(word or "not known")
            result = {"FAILURE": "failed", "EXPECTED": "pending"}.get(
                word, word.lower().replace("_", " "))
            found.append({"name": name, "workflow": workflow or None, "result": result})
    return found


class Checks(dict):
    """The results by their keys in `--json`. `names` are those that GitHub shows."""
    names = ()


def _checks(rollup):
    """The results of servo's two checks. Without a list, or with a full one, one that
    isn't there is not known."""
    absent = "NOT_KNOWN" if rollup is None or len(rollup) >= ROLLUP else "NOT_RUN"
    found, names = Checks(), {}
    for name, new, kind, label, key in SERVO:
        mine = [c for c in rollup or () if c["__typename"] == kind and c[label] in (name, new)]
        last = max(mine, key=lambda c: (c.get("status") == "QUEUED", c.get("startedAt") or ""),
                   default={key: absent})
        word = last.get(key) or "PENDING"
        found[name] = CHECKS.get(word, word.lower().replace("_", " "))
        names[name] = last.get(label)
    renamed = any(names[name] == new for name, new, *_ in SERVO)
    found.names = [names[name] or (new if renamed else name) for name, new, *_ in SERVO]
    return found


def _record(body):
    """servo's record at the start of a comment, or None if servo wouldn't count it."""
    if not body.startswith(MARK):
        return None
    try:
        r, end = json.JSONDecoder().raw_decode(body, len(MARK))
    except (ValueError, RecursionError):
        return None
    ok = (body.startswith(" -->", end) and isinstance(r, dict)
          and isinstance(r.get("commit"), str) and re.fullmatch("[0-9a-f]{40,64}", r["commit"])
          and type(r.get("round")) is int and 1 <= r["round"] <= 6
          and r.get("verdict") in ("pass", "fail") and isinstance(r.get("blockers"), list)
          and all(isinstance(x, str) for x in r["blockers"]))
    return r if ok else None


def _owners(folder, branch):
    """The `owners` in `servo.json` on `origin/<branch>`, in lower case, or None."""
    # A clone without all files would fetch a missing one, and so write to the project.
    argv = ["git", "-C", str(folder), "cat-file", "blob",
            f"refs/remotes/origin/{branch}:servo.json"]
    try:
        env = dict(os.environ, GIT_NO_LAZY_FETCH="1")
        done = subprocess.run(argv, capture_output=True, env=env)
        owners = json.loads(done.stdout)["owners"] if done.returncode == 0 else None
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        return None
    if not isinstance(owners, list):
        return None
    return {x.lower() for x in owners if isinstance(x, str)}


def _remarks(folder, pull):
    """The remarks of the last review that counts, or None, and why they aren't known."""
    unknown = "the remarks of servo's review aren't known: "
    if pull["comments"] >= COMMENTS:
        return None, (f"{unknown}`gh` gives only the first {COMMENTS} comments, so the last "
                      "review may be missing")
    if not pull["reviews"]:
        return None, None
    owners = _owners(folder, pull["base"])
    if owners is None:
        return None, (f"{unknown}there is no servo.json on origin/{pull['base']} with a list of "
                      "`owners` that can be read. It may only be missing in this clone: run "
                      "`git fetch`")
    for author, record in reversed(pull["reviews"]):
        if author in owners:
            said = record.get("remarks")
            return [x for x in said if isinstance(x, str)] if isinstance(said, list) else [], None
    return None, None


def _ask_gh(folder, repo, *args):
    """What one `gh pr list` printed, or None, and why it gave no answer."""
    argv = [GH, "pr", "list", *(["-R", repo] if repo else []), "--state", "all", *args]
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
    return done.stdout, ""


def read_github(folder, repo):
    """hopper's pull requests, or None, and what isn't known of them."""
    out, why = _ask_gh(folder, repo, "--search", "head:hopper/", "--limit", str(LIMIT),
                       "--json", FIELDS)
    if out is None:
        return None, why
    pulls = []
    try:
        answer = json.loads(out)
        for p in answer:
            branch = re.fullmatch(r"hopper/(\d+-\d+[a-z]?)", p["headRefName"])
            if not branch or p["isCrossRepository"]:
                continue
            ended = p["mergedAt"] or p["closedAt"]
            rollup = p["statusCheckRollup"]
            others = None if rollup is None else _others(rollup)
            reviews = [((c["author"] or {}).get("login", "").lower(), _record(c["body"]))
                       for c in p["comments"]]
            pulls.append({"slice": branch[1], "number": p["number"], "url": p["url"],
                          "title": p["title"], "state": p["state"], "draft": p["isDraft"],
                          "labels": {x["name"] for x in p["labels"]},
                          "created": _time(p["createdAt"]),
                          "ended": None if p["state"] == "OPEN" else _time(ended),
                          "by": (p["mergedBy"] or {}).get("login"),
                          "checks": _checks(rollup), "others": others,
                          "base": p["baseRefName"], "comments": len(p["comments"]),
                          "reviews": [x for x in reviews if x[1]],
                          "complete": rollup is not None and len(rollup) < ROLLUP})
    except (ValueError, KeyError, TypeError, AttributeError):
        return None, "the answer of `gh` can't be read"
    # The search finds nothing also in a repository that `gh` can't see (ADR-0026).
    if answer == []:
        out, why = _ask_gh(folder, repo, "--limit", "1", "--json", "number")
        if out is None:
            return None, why
    return pulls, f"only the latest {LIMIT} pull requests were asked for" * (len(answer) >= LIMIT)


def _when(at):
    return f"{at.astimezone():%Y-%m-%d %H:%M}"


def _judge(slice_id, s, pull, decision, by_hopper, now):
    """The state of a slice, a few words on it, and what the owner can do."""
    step, on = s.get("step"), pull or {"state": None, "draft": True}
    green = not pull or set(pull["checks"].values()) == {"passed"}
    # Whether something that GitHub says is against merging, and whether it said all.
    against = bool(pull) and (bool(pull["others"]) or not set(
        pull["checks"].values()) <= {"passed", "not known"})
    unsure = bool(pull) and not (pull["complete"] and green)
    look = "look at it first: not every check has passed"
    ask = "look at it on GitHub first"
    again = (f"to have it built, delete the branch hopper/{slice_id} if it is still there: "
             "hopper doesn't start the slice before that")
    if on["state"] == "MERGED" or not pull and step == "merged":
        who = "hopper" if by_hopper else on.get("by") or "somebody"
        words = f"by {who}, {_when(pull['ended'])}" if pull else _when(s["last"]["at"])
        return ("merged", f"only a proposed decision, {words}", again) if decision else (
            "merged", words, None)
    if on["state"] == "CLOSED" or not pull and step == "closed":
        return "closed", _when(pull["ended"] if pull else s["last"]["at"]), again
    if decision:
        return ("waiting", "stopped at a decision",
                "accept the decision that it proposes, or refuse it")
    # With a pull request only GitHub's label counts: the owner may have repaired it since.
    if "stuck" in pull["labels"] and (on["draft"] or not green) if pull else step == "stuck":
        todo = f"take it over, or delete the branch hopper/{slice_id} to have it tried again"
        if pull and green:
            todo = look if against else ask if unsure else (
                "both checks have passed since: mark it ready and merge it, or close it")
        return "stuck", "every try has failed", todo
    if step == "ready" or not on["draft"]:
        if against:
            return "waiting", "ready for review, but not every check has passed", look
        if unsure:
            return "waiting", "ready for review, but not every check is known", ask
        return "waiting", "ready for review", "merge it or close it" if pull else (
            "see on GitHub whether every check has passed, then merge it or close it")
    if s.get("waits"):
        return "held_up", "held up, and the next `hopper run` tries again", None
    if not s:
        return "open", "a draft" if pull else "claimed by another computer", None
    last, run = s["last"], _running(s, now)
    what = "the review" if last.get("job") == "review" else f"try {s['n']}"
    if run:
        until = _when(datetime.fromtimestamp(run["until"], timezone.utc))
        return "open", (f"{what} runs since {_when(run['at'])}, until {until} at the latest, "
                        "unless hopper was stopped"), None
    words = f"{what} was cut off" if last["what"] == "start" else STEPS.get(
        step, "the log says too little").format(n=s["n"])
    if last.get("void"):
        words = f"the last worker didn't start; `hopper run` says why. Before that: {words}"
    return "open", f"{words}. Last line of the log: {_when(last['at'])}", None


def _runs(s, since, now):
    """A slice's runs that count, each marked if it still goes on."""
    running = _running(s, now) if s else None
    return [{**r, "running": r is running} for r in s.get("runs", {}).values()
            if not since or r["at"] >= since]


def _lost(torn, strange):
    """Whether lines that aren't understood may hide a cost."""
    return bool(torn) or any(e.get(k) is not None for e in strange for k in ("cost", "run", "cap"))


def _row(slice_id, s, pull, since, now):
    runs = _runs(s, since, now)
    elsewhere = not s or s["step"] == "lost" or bool(
        pull and s["pull"] and pull["number"] != s["pull"])
    s = {} if elsewhere else s  # what the log says of it is about an earlier attempt
    decision = "decision" in pull["labels"] if pull else s.get("step") == "stopped"
    ended = pull["ended"] if pull else s["last"]["at"] if s.get("step") == "merged" else None
    # hopper also logs, in a later run, that somebody else has merged. Its own comes at once.
    by_hopper = bool(pull and ended and s.get("step") == "merged" and s["reviewed"] and abs(
        s["last"]["at"] - ended) < timedelta(minutes=2))
    state, detail, todo = _judge(slice_id, s, pull, decision, by_hopper, now)
    repaired = s.get("step") == "stuck" and state in ("waiting", "open")
    spent = runs or not elsewhere
    return {"slice": slice_id, "title": pull and pull["title"], "state": state,
            "state_from": "github" if pull else "log", "decision": decision, "detail": detail,
            "next": todo, "reason": None if repaired else s.get("waits") or s.get("reason"),
            "pr": pull["url"] if pull else s.get("pr"),
            "checks": pull and pull["checks"], "other_checks": pull and pull["others"],
            "checks_complete": pull and pull["complete"], "merged_by": pull and pull["by"],
            "merged_by_hopper": by_hopper if pull else None,
            "merged_at": ended.isoformat() if ended and state == "merged" else None,
            "remarks": None,
            "tries": sum(r.get("job") == "worker" and not r.get("void") for r in runs)
            if spent else None, "cost": _costs(runs, elsewhere) if spent else None
            }, runs, ended, elsewhere


def _git(folder, *args):
    try:
        done = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True)
    except OSError:
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def _log(folder):
    """Where hopper's log of this folder's clone is, or None outside a git repository."""
    common = _git(folder, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(common, "hopper", "log.jsonl") if common else None


def not_counted(folder, project, since=None, now=None):
    """The line of `gauge spend` on what hopper's log says it spent, or None (spec 026-03).
    `since` is the day as `--since` has it. The amount is the report's without GitHub."""
    path = _log(folder)
    if not path:
        return None
    try:
        events, torn, strange = read_log(path)
    except FileNotFoundError:
        return None
    except OSError as e:
        return (f"{project}: hopper's log can't be opened: {e.strerror}. "
                "What its workers and reviews cost isn't counted here")
    try:
        start, readable = since and datetime.strptime(since, "%Y-%m-%d").astimezone(), True
    except (ValueError, OverflowError, OSError):
        start, readable = None, False  # `cost.py` took it, so which runs count isn't known
    now = now or datetime.now(timezone.utc)
    slices = read_slices(events).values()
    runs = [r for s in slices for r in _runs(s, start, now)]
    lost = _lost(torn, strange)
    if all(r.get("void") for r in runs):
        if not lost:
            return None
        runs = []
    cost = _costs(runs, lost or any(s["step"] == "lost" for s in slices))["total"]
    amount = _amount(cost) if readable else "not known"
    return (f"{project}: not counted here is what hopper's workers and reviews cost: {amount}. "
            "See `gauge report` in its folder")


def build(folder, since=None, now=None):
    now = now or datetime.now(timezone.utc)
    path = _log(folder)
    if not path:
        raise ReportError("this folder isn't in a git repository")
    repo = re.search(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?/?$",
                     _git(folder, "remote", "get-url", "origin") or "")
    repo, notes = repo and repo[1], []
    pulls, why = read_github(folder, repo)
    if why:
        notes.append(f"GitHub: {why}")
    if pulls is None:
        notes.append("what was merged or closed since hopper ended")
    try:
        events, torn, strange = read_log(path)
        log = True
    except OSError as e:
        missing = ("there is no log of hopper in this clone (hopper keeps it in the clone where "
                   "it runs)") if isinstance(e, FileNotFoundError) else \
            f"hopper's log can't be opened: {e.strerror}"
        if pulls is None:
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
    last = events[-1] if events else {"what": None}  # any later line shows hopper at work again
    lost = _lost(torn, strange)
    ids = {*slices, *(p["slice"] for p in pulls or ())}
    for slice_id in sorted(ids, key=lambda x: ([int(n) for n in re.findall(r"\d+", x)], x)):
        s = slices.get(slice_id, {})
        mine = [p for p in pulls or () if p["slice"] == slice_id and (
            not s.get("claimed") or p["created"] >= s["claimed"] or p["number"] == s["pull"])]
        pull = max(mine, key=lambda p: p["number"], default=None)
        row, its_runs, ended, elsewhere = _row(slice_id, s, pull, since, now)
        runs += its_runs
        latest = max(x for x in (s and s["last"]["at"], ended, pull and pull["created"]) if x)
        if since and row["state"] in ("merged", "closed") and latest < since:
            continue
        rows.append(row)
        if pull and row["state"] == "merged":
            row["remarks"], unsaid = _remarks(folder, pull)
            if unsaid:
                notes.append(f"{slice_id}: {unsaid}")
        if pull and row["state"] not in ("merged", "closed") and not pull["complete"]:
            notes.append(f"{slice_id}: GitHub's answer " + (
                "doesn't have its checks" if pull["others"] is None else
                f"stops at {ROLLUP} checks, so there may be more"))
        if log and elsewhere:
            lost = True
            notes.append(f"{slice_id}: " + ("another computer has it, so what it spent there isn't "
                         "known" if s else "not in this clone's log, so its tries and cost "
                         "aren't known"))
        if pulls is not None and not pull and s["pull"]:
            notes.append(f"{slice_id}: GitHub doesn't show its pull request")
    return {"v": 1, "project": repo, "at": now.isoformat(), "since": since and since.isoformat(),
            "log": log, "github": pulls is not None, "slices": rows,
            "stopped_early": {"at": last["at"].isoformat(), "reason": last.get("reason")}
            if last["what"] == "ended" else None,
            "cost": _costs(runs, lost) if log else None,
            "earlier_runs": sum(len(s["runs"]) for s in slices.values()) - len(runs),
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


def _short(reason):
    words = "; ".join(x.strip() for x in str(reason or "").split("\n"))
    return words if len(words) < 400 else words[:400] + "…"


def text(data):
    """The report for a terminal. Reasons and titles may hold what a worker wrote."""
    since = f" since {_when(_time(data['since']))}" if data["since"] else ""
    rows = data["slices"]
    out = [f"hopper in {data['project'] or 'this project'}, {_when(_time(data['at']))}"]
    if stop := data["stopped_early"]:
        out += ["", f"hopper stopped early at {_when(_time(stop['at']))}: "
                + (_short(stop["reason"]) or "no reason given")]
    for heading, states in HEADINGS:
        mine = [r for r in rows if r["state"] in states]
        out += ["", f"{heading}: {len(mine)}"] if mine else []
        for r in mine:
            title = (r["title"] or "").replace(f"({r['slice']})", "")
            alone = r["state_from"] == "log" and (r["pr"] or not data["github"])
            reason = "" if r["state"] == "merged" else _short(r["reason"])
            label = "note" if r["state"] == "waiting" else "why"
            checks = r["checks"] and r["state"] not in ("merged", "closed") and ", ".join(
                [f"{name} {v}" for name, v in zip(r["checks"].names, r["checks"].values())]
                + [f"{c['name']} {c['result']}" for c in r["other_checks"] or ()])
            cost = "tries and cost not known" if r["cost"] is None else _spent(
                r["cost"], r["tries"]) if r["cost"]["total"]["runs"] else f"no run{since}"
            out.append(f"  {r['slice']}  {title}".rstrip())
            out += [f"      {line}" for line in (
                r["detail"] + (" (by the log alone)" if alone else ""),
                *(f"remark: {x}" for x in r["remarks"] or ()),
                reason and f"{label}: {reason}",
                checks, r["next"] and f"next: {r['next']}", cost, r["pr"]) if line]
    out += [] if rows else ["", f"Nothing from hopper{since}."]
    if data["cost"]:
        tries = sum(r["tries"] or 0 for r in rows)
        out += ["", f"Cost{since}: {_amount(data['cost']['total'])}"]
        out += [f"      {_spent(data['cost'], tries)}"] if data["cost"]["total"]["runs"] else []
        if data["earlier_runs"]:
            out.append("      runs that started earlier and aren't counted: "
                       f"{data['earlier_runs']}")
    if data["not_known"]:
        out += ["", "Not known", *(f"  - {x}" for x in data["not_known"])]
    # Also half of a surrogate pair, which JSON can hold and a terminal can't be given.
    unfit = r"[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069\ud800-\udfff]"
    return "".join(re.sub(unfit, " ", line) + "\n" for line in out)

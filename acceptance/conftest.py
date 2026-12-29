"""What the acceptance tests share: a made-up project, with stand-ins for `gh` and `cost.py`.

test/conftest.py keeps every test away from the real logs, the home folder and the network. This
file hands its names on, as both folders have a conftest and a run over both sees only one.
"""

import importlib.util
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest

about = importlib.util.spec_from_file_location(
    "stand_ins", Path(__file__).resolve().parent.parent / "test/conftest.py")
sys.modules["stand_ins"] = stand_ins = importlib.util.module_from_spec(about)
about.loader.exec_module(stand_ins)
ROOT, FIXTURES, isolated = stand_ins.ROOT, stand_ins.FIXTURES, stand_ins.isolated
git, write, run_gauge = stand_ins.git, stand_ins.write, stand_ins.run_gauge
fixture_setup, GIT_ENV = stand_ins.fixture_setup, stand_ins.GIT_ENV

NOON = datetime(2026, 3, 1, 12, 0).astimezone()  # in local time, as `--since` is
GH = """#!/bin/sh
echo "$*" >> '{0}/calls'
echo "prompt=$GH_PROMPT_DISABLED stdin=$(cat)" >> '{0}/asked'
case " $* " in *" --search "*) n=search ;; *) n=plain ;; esac
cat "{0}/$n.out"
cat "{0}/$n.err" >&2
exit "$(cat "{0}/$n.code")"
"""


class Project:
    """A git repository `acme/shop`, or another name, and what stands around it."""

    def __init__(self, base, name="shop"):
        self.base, self.path, self.id = base, base / name, f"acme/{name}"
        self.path.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("remote", "add", "origin", f"git@github.com:acme/{name}.git")

    def git(self, *args, **more):
        return git(self.path, *args, **more)

    # hopper's log

    @staticmethod
    def event(what, slice_id="001-01", minutes=0, **more):
        at = NOON + timedelta(minutes=minutes)
        return {"time": at.isoformat(), "slice": slice_id, "what": what, "try": None,
                "cost": None, "reason": None, **more}

    def run(self, cost, job="worker", slice_id="001-01", minutes=0, cap=1.5):
        """A worker's try or a review, of ten minutes. A `cost` of None isn't known."""
        key = {"run": f"{slice_id}-{job}-{minutes}", "cap": cap, "try": 1}
        until = (NOON + timedelta(minutes=minutes + 30)).timestamp()
        return [self.event("start", slice_id, minutes, job=job, until=until, **key),
                self.event("end", slice_id, minutes + 10, cost=cost, **key)]

    def running(self):
        """A try that has started and has 15 minutes left, by the clock of this computer."""
        return {**self.event("start"), "time": datetime.now().astimezone().isoformat(),
                "run": "now", "job": "worker", "cap": 1.5, "try": 2, "until": time.time() + 900}

    def never_started(self):
        """A worker that didn't start: no try, and nothing spent."""
        start, end = self.run(0, minutes=40)
        return [start, {**end, "void": True}]

    def built(self, slice_id="001-01", pull=7):
        """A slice that waits for the owner: a try for $1.00 and a review for $0.25."""
        url = f"https://github.com/{self.id}/pull/{pull}"
        return [self.event("claim", slice_id, base="b"), *self.run(1.0, slice_id=slice_id),
                self.event("pr", slice_id, 12, pr=url, pull=pull),
                *self.run(0.25, "review", slice_id, 14, 2),
                self.event("reviewed", slice_id, 25), self.event("ready", slice_id, 26)]

    def log(self, *lines):
        text = "".join((x if isinstance(x, str) else json.dumps(x)) + "\n" for x in lines)
        write(self.path, ".git/hopper/log.jsonl", text)

    def log_is_a_folder(self):
        (self.path / ".git/hopper/log.jsonl").mkdir(parents=True)

    # GitHub

    def answers(self, which, out="", err="", code=0):
        """What `gh` answers: `search` is the call with `--search`, `plain` any other."""
        out = out if isinstance(out, str) else json.dumps(out)
        for kind, text in (("out", out), ("err", err), ("code", str(code))):
            write(self.base, f"gh/{which}.{kind}", text)

    def calls(self, name="calls"):
        path = self.base / "gh" / name
        return path.read_text().splitlines() if path.exists() else []

    @staticmethod
    def pull(number, slice_id, **more):
        """An open pull request that waits for the owner, as `gh pr list --json` gives it."""
        checks = [{"__typename": "CheckRun", "name": "servo", "status": "COMPLETED",
                   "conclusion": "SUCCESS", "startedAt": "2026-03-01T12:20:00Z"},
                  {"__typename": "StatusContext", "context": "servo-review", "state": "SUCCESS",
                   "startedAt": "2026-03-01T12:21:00Z"}]
        return {"number": number, "url": f"https://github.com/acme/shop/pull/{number}",
                "title": f"feat: A thing ({slice_id})", "state": "OPEN", "isDraft": False,
                "isCrossRepository": False, "headRefName": f"hopper/{slice_id}", "labels": [],
                "createdAt": "2026-03-03T00:00:00Z", "closedAt": None,
                "mergedAt": None, "mergedBy": None, "statusCheckRollup": checks,
                "baseRefName": "main", "comments": [], **more}

    # gauge

    def spent(self, amount, **more):
        """A record as `cost.py --records` prints it, for a session in this project."""
        return {"v": 1, "host": "claude", "session": "s-1", "at": "2026-03-01T12:00:00Z",
                "amount": amount, "unit": "usd", "model": "m", "agent": None, "skill": None,
                "project": self.id, "activity": "implement", "activity_source": "tag",
                "release": None, "spec": None, "slice": None, "item_source": "none",
                "run_id": None, "cwd": str(self.path), "branch": "main", "tags": {}, **more}

    def listed(self, *others, records=None):
        """Put the projects in the list, and have `cost.py` print the records."""
        projects = [{"id": p.id, "path": str(p.path)} for p in (self, *others)]
        self.list_folders(projects)
        records = [self.spent(1.5)] if records is None else records
        data = write(self.base, "records.jsonl", "".join(json.dumps(r) + "\n" for r in records))
        write(self.base, "cost.py", f"import sys\nsys.stdout.write(open({str(data)!r}).read())\n")

    def list_folders(self, projects):
        write(self.base, "config.json", json.dumps({"version": 1, "projects": projects}))

    def gauge(self, *args, stdin="", cwd=None):
        """Run gauge as a person would, in the project's folder."""
        env = dict(os.environ, PYTHONPATH=str(ROOT), GAUGE_CONFIG=str(self.base / "config.json"),
                   GAUGE_COST_PY=str(self.base / "cost.py"), GAUGE_JIG="/nonexistent/jig",
                   SERVO_LEDGER=str(self.base / "no-ledger"), PYTHONIOENCODING="utf-8",
                   PATH=f"{self.base / 'bin'}{os.pathsep}{os.environ['PATH']}")
        env.pop("NO_COLOR", None)
        return subprocess.run([sys.executable, "-m", "gauge", *args], cwd=cwd or self.path,
                              env=env, input=stdin, capture_output=True, encoding="utf-8")

    def json(self, *args):
        done = self.gauge(*args, "--json")
        assert done.returncode == 0, done.stderr
        return json.loads(done.stdout)

    def tree(self):
        return {str(p.relative_to(self.path)): p.read_bytes() if p.is_file() else None
                for p in self.path.rglob("*")}


@pytest.fixture
def shop(tmp_path):
    """The project, without a log, without pull requests, and in no list."""
    it = Project(tmp_path)
    write(tmp_path, "bin/gh", GH.format(tmp_path / "gh")).chmod(0o755)
    for which in ("search", "plain"):
        it.answers(which, [])
    return it


@pytest.fixture
def other(shop, tmp_path):
    """A second project, acme/bank."""
    return Project(tmp_path, "bank")

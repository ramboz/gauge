"""Spec 025: `gauge report`, from hopper's log and GitHub. All of the data is invented."""

import json
import os
from datetime import datetime, timedelta, timezone

import pytest
from conftest import git, run_gauge, write

from gauge import report

T0 = datetime(2026, 3, 1, 22, 0, tzinfo=timezone.utc)
URL = "https://github.com/acme/shop/pull/"


def at(minutes):
    return T0 + timedelta(minutes=minutes)


def ev(minutes, slice_id, what, **more):
    """A line as hopper writes it."""
    return {
        "time": at(minutes).isoformat(),
        "slice": slice_id,
        "what": what,
        "try": None,
        "cost": None,
        "reason": None,
        **more,
    }


def run(minutes, slice_id, number, cost, job="worker", cap=1.5, end=True, **more):
    """A run of ten minutes: its start, and its end."""
    key = {"try": number, "run": f"{slice_id}-{job}-{minutes}", "cap": cap}
    start = ev(
        minutes,
        slice_id,
        "start",
        job=job,
        until=at(minutes + 30).timestamp(),
        place="/tmp/hop-secret-place",
        **key,
    )
    return [start] + [ev(minutes + 10, slice_id, "end", cost=cost, **key, **more)] * end


def built(minutes, slice_id, pull, cost=1.0, review=0.25, last="ready"):
    """A slice that went through at the first try."""
    pr = {"try": 1, "pr": f"{URL}{pull}", "pull": pull}
    return [
        ev(minutes, slice_id, "claim", base="b"),
        *run(minutes, slice_id, 1, cost),
        ev(minutes + 11, slice_id, "taken", cost=cost, head="h"),
        ev(minutes + 12, slice_id, "pr", **pr),
        ev(minutes + 13, slice_id, "checked"),
        *run(minutes + 14, slice_id, 1, review, "review", 2),
        ev(minutes + 25, slice_id, "reviewed"),
        ev(minutes + 26, slice_id, last),
    ]


def pr(
    number,
    slice_id,
    state="OPEN",
    draft=False,
    labels=(),
    servo="SUCCESS",
    review="SUCCESS",
    **more,
):
    """A pull request as `gh pr list --json` gives it."""
    checks = [
        {
            "__typename": "CheckRun",
            "name": "servo",
            "workflowName": "servo",
            "status": "COMPLETED",
            "conclusion": servo,
            "startedAt": "2026-03-01T22:20:00Z",
        }
    ] * (servo is not None)
    checks += [
        {
            "__typename": "StatusContext",
            "context": "servo-review",
            "state": review,
            "startedAt": "2026-03-01T22:21:00Z",
        }
    ] * (review is not None)
    return {
        "number": number,
        "url": f"{URL}{number}",
        "title": f"feat: A thing ({slice_id})",
        "state": state,
        "isDraft": draft,
        "isCrossRepository": False,
        "headRefName": f"hopper/{slice_id}",
        "labels": [{"name": x} for x in labels],
        "createdAt": "2026-03-01T22:12:00Z",
        "closedAt": "2026-03-01T23:00:00Z" if state == "CLOSED" else None,
        "mergedAt": None,
        "mergedBy": None,
        "statusCheckRollup": checks,
        "baseRefName": "main",
        "comments": [],
        **more,
    }


def merged(number, slice_id, by="owner", when="2026-03-02T06:30:00Z", **more):
    return pr(
        number, slice_id, "MERGED", mergedBy={"login": by}, mergedAt=when, closedAt=when, **more
    )


@pytest.fixture
def shop(tmp_path, monkeypatch):
    """A project, and a stand-in for `gh`, without a login until it gets pull requests."""

    class Shop:
        path = tmp_path / "shop"
        calls = tmp_path / "gh-calls"

        def log(self, *lines):
            text = "".join((x if isinstance(x, str) else json.dumps(x)) + "\n" for x in lines)
            write(self.path, ".git/hopper/log.jsonl", text)

        def gh(self, *pulls, raw=None, code=0, err=""):
            write(tmp_path, "gh-out", json.dumps(pulls) if raw is None else raw)
            write(tmp_path, "gh-err", err)
            stub = write(
                tmp_path,
                "bin/gh",
                f"#!/bin/sh\necho \"$@\" >> '{self.calls}'\ncat '{tmp_path}/gh-out'\n"
                f"cat '{tmp_path}/gh-err' >&2\nexit {code}\n",
            )
            stub.chmod(0o755)

        def data(self, now=600, since=None, folder=None):
            return report.build(folder or self.path, since, at(now))

        def one(self, **more):
            [found] = self.data(**more)["slices"]
            return found

        def text(self, **more):
            return report.text(self.data(**more))

    it = Shop()
    it.path.mkdir()
    git(it.path, "init", "-q")
    git(it.path, "remote", "add", "origin", "git@github.com:acme/shop.git")
    it.gh(
        raw="",
        code=4,
        err="To get started with GitHub CLI, please run:  gh auth login\nMore words\n",
    )
    monkeypatch.setenv("PATH", f"{tmp_path / 'bin'}{os.pathsep}{os.environ['PATH']}")
    return it


# 025-01: what the log says, and what it cost


def test_it_works_from_a_folder_below_and_a_linked_worktree_without_a_registry(shop, tmp_path):
    shop.log(*built(0, "001-01", 7))
    git(shop.path, "commit", "-q", "--allow-empty", "-m", "x")
    git(shop.path, "worktree", "add", "-q", str(tmp_path / "linked"))
    below = shop.path / "a" / "b"
    below.mkdir(parents=True)
    for folder in (shop.path, below, tmp_path / "linked"):
        out = run_gauge("report", cwd=folder, env={"GAUGE_CONFIG": str(tmp_path / "absent")})
        assert out.returncode == 0 and "001-01" in out.stdout, out


def test_outside_a_repository_it_exits_2(shop, tmp_path):
    (tmp_path / "plain").mkdir()
    out = run_gauge(
        "report", cwd=tmp_path / "plain", env={"GIT_CEILING_DIRECTORIES": str(tmp_path)}
    )
    assert (out.returncode, out.stdout) == (2, "") and "git repository" in out.stderr


CLAIM = ev(0, "001-01", "claim", base="b")
FAILED = [*run(0, "001-01", 1, 1.0), ev(11, "001-01", "failed", reason="nothing was committed")]
PR = ev(12, "001-01", "pr", pr=f"{URL}7", pull=7)


@pytest.mark.parametrize(
    "lines, state, words",
    [
        (built(0, "001-01", 7), "waiting", "merge it"),
        (built(0, "001-01", 7, last="merged"), "merged", "Merged: 1"),
        (
            [CLAIM, *run(0, "001-01", 1, 1), ev(12, "001-01", "stopped", pr=f"{URL}7", pull=7)],
            "waiting",
            "decision",
        ),
        (
            [CLAIM, *FAILED, ev(30, "001-01", "stuck", reason="nothing was committed")],
            "stuck",
            "nothing was committed",
        ),
        (
            [CLAIM, PR, ev(50, "001-01", "waits", reason="there is no job")],
            "held_up",
            "there is no job",
        ),
        (
            [
                CLAIM,
                PR,
                ev(50, "001-01", "waits", reason="there is no job"),
                ev(60, "001-01", "checked"),
            ],
            "open",
            "review",
        ),
        ([CLAIM, *FAILED], "open", "nothing was committed"),
        ([CLAIM], "open", "no try"),
        ([CLAIM, ev(1, "001-01", "lost")], "open", "another computer"),
        (
            [*built(0, "001-01", 7, last="stuck"), ev(90, "001-01", "claim", base="c")],
            "open",
            "no try",
        ),
    ],
)
def test_the_state_of_a_slice(shop, lines, state, words):
    shop.log(*lines)
    assert shop.one()["state"] == state
    assert words in shop.text()


def test_tries_and_costs_are_apart_for_each_slice_and_in_sum(shop):
    second = [*run(20, "001-02", 2, 0.5), *run(35, "001-02", 2, 0.2, "review", 2)]
    void = run(50, "001-02", 3, 0, void=True)
    shop.log(
        *built(0, "001-01", 7), ev(0, "001-02", "claim"), *run(1, "001-02", 1, 0.75), *second, *void
    )
    data = shop.data()
    first, other = data["slices"]
    assert (first["tries"], other["tries"]) == (1, 2)
    assert [other["cost"][k]["usd"] for k in ("builder", "review", "total")] == [1.25, 0.2, 1.45]
    assert [data["cost"][k]["usd"] for k in ("builder", "review", "total")] == [2.25, 0.45, 2.7]
    assert data["cost"]["total"]["complete"]
    text = report.text(data)
    assert (
        "tries: 2, $1.25; reviews: 1, $0.20" in text and "$2.70" in text and "at least" not in text
    )


def test_an_unknown_cost_is_named_with_the_cap_and_never_zero(shop):
    shop.log(CLAIM, *run(0, "001-01", 1, 1.2), *run(20, "001-01", 2, None))
    total = shop.one()["cost"]["builder"]
    assert total == {
        "usd": 1.2,
        "complete": False,
        "runs": 2,
        "unknown_runs": 1,
        "running": 0,
        "cap_usd": 1.5,
    }
    text = shop.text()
    assert "at least $1.20" in text and "cap of $1.50" in text


@pytest.mark.parametrize("cost", [None, "1.2", -1, True, float("nan"), float("inf")])
def test_if_no_cost_is_known_it_reads_not_known(shop, cost):
    shop.log(CLAIM, *run(0, "001-01", 1, cost))
    assert shop.one()["cost"]["total"]["usd"] is None
    text = shop.text()
    assert "not known" in text and "$0" not in text and "cap of $1.50" in text


def test_a_start_or_an_end_alone_still_counts(shop):
    start, end = run(0, "001-01", 1, 0.9)
    shop.log(CLAIM, start)
    assert shop.one()["cost"]["total"]["unknown_runs"] == 1
    shop.log(CLAIM, end)  # its start is torn, so nobody knows whether it was a try or a review
    cost = shop.one()["cost"]
    assert (cost["total"]["usd"], cost["builder"]["usd"], cost["other"]["usd"]) == (0.9, 0, 0.9)
    assert "$0.90" in shop.text()


def test_a_run_goes_on_until_its_time_is_over_or_the_log_moves_on(shop):
    shop.log(CLAIM, *run(0, "001-01", 1, None, end=False))
    assert shop.one(now=20)["cost"]["total"]["running"] == 1
    assert "still running" in shop.text(now=20) and "cut off" not in shop.text(now=20)
    assert shop.one(now=40)["cost"]["total"]["running"] == 0
    assert "cut off" in shop.text(now=40) and "still running" not in shop.text(now=40)
    shop.log(
        CLAIM,
        *run(0, "001-01", 1, None, end=False),
        ev(5, "001-01", "failed", reason="hopper was stopped"),
    )
    assert shop.one(now=20)["cost"]["total"]["running"] == 0


def test_unknown_keys_kinds_and_torn_lines_are_tolerated_counted_and_shown(shop):
    lines = [dict(x, mood="new") for x in built(0, "001-01", 7)]
    shop.log(*lines)
    plain = shop.data()
    assert (
        plain["unreadable_lines"],
        plain["unknown_kinds"],
        plain["cost"]["total"]["complete"],
    ) == (0, {}, True)
    shop.log(*lines, ev(30, "001-01", "paused"), ev(31, "001-01", "paused"))
    data = shop.data()
    assert data["unknown_kinds"] == {"paused": 2} and data["slices"] == plain["slices"]
    assert data["cost"]["total"]["complete"] and "paused" in report.text(data)
    shop.log(*lines, ev(30, "001-01", "paused", cost=3))
    assert not shop.data()["cost"]["total"]["complete"]
    torn = [
        '{"time": "2026-03-',
        "[1]",
        "null",
        '{"slice": "001-01"}',
        json.dumps(ev(1, 5, "claim")),
        json.dumps(ev(1, "001-01", "end", cost=1)),
        "[" * 100000,
        "\udcff".encode("utf-8", "replace").decode(),
    ]
    shop.log(*torn, *lines)
    data = shop.data()
    assert data["unreadable_lines"] == len(torn) and data["slices"] == plain["slices"]
    text = report.text(data)
    assert f"can't be read: {len(torn)}" in text and "at least $1.25" in text


def test_since_counts_runs_from_then_and_keeps_what_isnt_over(shop):
    shop.log(
        *built(0, "001-01", 7, last="merged"),
        *built(0, "001-02", 8, last="stuck"),
        ev(0, "001-03", "claim"),
        *run(0, "001-03", 1, 4.0),
        *run(200, "001-03", 2, 0.5),
    )
    data = shop.data(since=at(100))
    assert [s["slice"] for s in data["slices"]] == ["001-02", "001-03"]
    assert [s["tries"] for s in data["slices"]] == [0, 1]
    assert data["cost"]["total"]["usd"] == 0.5
    assert len(shop.data(since=at(26))["slices"]) == 3


def test_since_takes_a_day_or_a_minute_in_local_time(shop):
    shop.log(*built(0, "001-01", 7))
    for when in ("2026-03-01", "2026-03-01T18:30"):
        out = run_gauge("report", "--json", "--since", when, cwd=shop.path)
        assert out.returncode == 0, out.stderr
        assert (
            datetime.fromisoformat(json.loads(out.stdout)["since"])
            == datetime.fromisoformat(when).astimezone()
        )


@pytest.mark.parametrize(
    "when",
    [
        "yesterday",
        "",
        "it's",
        "2026-02-30",
        "2026-3-1",
        "20260301",
        "2026-W10-1",
        "2026-03-01T18",
        "2026-03-01T24:00",
        "2026-03-01T18:30Z",
        "2026-03-01 18:30",
        "2026-03-01\n",
        "\u0662\u0660\u0662\u0666-03-01",
    ],
)
def test_since_refuses_any_other_value_in_plain_words(shop, when):
    out = run_gauge("report", f"--since={when}", cwd=shop.path)
    assert (out.returncode, out.stdout) == (2, "")
    assert out.stderr.splitlines()[-1] == (
        "gauge report: error: argument --since: must be YYYY-MM-DD or YYYY-MM-DDTHH:MM, "
        f"in local time, not {when!r}"
    )


@pytest.mark.parametrize("zone", ["UTC", "Europe/Berlin", "America/New_York"])
@pytest.mark.parametrize("when", ["0001-01-01", "9999-12-31", "9999-12-31T23:59"])
def test_since_a_day_far_away_works_or_is_refused(shop, monkeypatch, zone, when):
    monkeypatch.setenv("TZ", zone)
    shop.log(*built(0, "001-01", 7))
    out = run_gauge("report", "--since", when, cwd=shop.path)
    assert out.returncode in (0, 2) and "Traceback" not in out.stderr, out.stderr
    if out.returncode:
        assert out.stderr.splitlines()[-1].endswith(f"in local time, not '{when}'")


def tree(root):
    return {
        str(p.relative_to(root)): (p.stat().st_mtime_ns, p.read_bytes() if p.is_file() else None)
        for p in root.rglob("*")
    }


def test_nothing_is_written_and_no_path_is_shown(shop):
    shop.log(*built(0, "001-01", 7), CLAIM, *run(40, "001-01", 1, None, end=False))
    before = tree(shop.path)
    for more in ([], ["--json"]):
        out = run_gauge("report", *more, cwd=shop.path)
        assert out.returncode == 0
        assert "secret-place" not in out.stdout and str(shop.path) not in out.stdout + out.stderr
    assert tree(shop.path) == before


def test_control_characters_dont_reach_the_terminal(shop):
    shop.log(CLAIM, ev(30, "001-01", "stuck", reason="one\n\x1b[2Jtwo\x07\u202e " + "x" * 5000))
    text = shop.text()
    assert "one" in text and "two" in text
    assert not {"\x1b", "\x07", "\u202e"} & set(text) and max(map(len, text.split("\n"))) < 500


def test_a_slice_whose_claim_is_torn_is_still_shown(shop):
    shop.log("{torn", *built(0, "001-01", 7)[1:], ev(5, "001-02", "end", run="r", cap=1, cost=1))
    first, second = shop.data()["slices"]
    assert (first["state"], first["tries"], second["state"]) == ("waiting", 1, "open")
    assert "says too little" in shop.text()


# 025-02: what became of it on GitHub


def test_it_asks_once_and_only_reads(shop):
    shop.log(*built(0, "001-01", 7))
    shop.gh(
        pr(7, "001-01"),
        pr(8, "009-09", isCrossRepository=True),
        pr(9, "x", headRefName="hopper/notes"),
    )
    assert [s["slice"] for s in shop.data()["slices"]] == ["001-01"]
    [call] = shop.calls.read_text().splitlines()
    assert call.startswith("pr list ") and "-R acme/shop" in call and "--state all" in call


def test_github_counts_where_the_log_is_behind(shop):
    shop.log(*built(0, "001-01", 7), *built(0, "001-02", 8, last="merged"))
    shop.gh(merged(7, "001-01"), merged(8, "001-02", when=at(26).isoformat()))
    first, second = shop.data()["slices"]
    assert (first["state"], first["merged_by"], first["state_from"]) == (
        "merged",
        "owner",
        "github",
    )
    assert datetime.fromisoformat(first["merged_at"]) == datetime(
        2026, 3, 2, 6, 30, tzinfo=timezone.utc
    )
    assert (second["merged_by"], second["merged_by_hopper"], first["merged_by_hopper"]) == (
        "owner",
        True,
        False,
    )
    text = shop.text()
    assert (
        "by owner" in text and "by hopper" in text and "A thing" in text and "Waiting" not in text
    )


@pytest.mark.parametrize(
    "pull, state, words",
    [
        (pr(7, "001-01", draft=True), "open", "servo passed"),
        (pr(7, "001-01"), "waiting", "merge it"),
        (pr(7, "001-01", draft=True, labels=["decision"]), "waiting", "decision"),
        (pr(7, "001-01", draft=True, labels=["stuck"], servo="FAILURE"), "stuck", "hopper/001-01"),
        (
            pr(7, "001-01", "CLOSED", closedAt="2026-03-02T06:30:00Z"),
            "closed",
            "Closed without merging",
        ),
    ],
)
def test_the_state_of_a_pull_request(shop, pull, state, words):
    shop.log(CLAIM, *run(0, "001-01", 1, 1), PR)
    shop.gh(pull)
    assert (shop.one()["state"], shop.one()["pr"]) == (state, f"{URL}7")
    text = shop.text()
    assert words in text and f"{URL}7" in text


def test_a_merged_decision_isnt_shown_as_built(shop):
    shop.log(CLAIM, ev(12, "001-01", "stopped", pr=f"{URL}7", pull=7))
    shop.gh(merged(7, "001-01", labels=["decision"]))
    assert (shop.one()["state"], shop.one()["decision"]) == ("merged", True)
    assert "only a proposed decision" in shop.text()


def test_a_ready_one_that_the_owner_made_a_draft_again_still_waits(shop):
    shop.log(*built(0, "001-01", 7))
    shop.gh(pr(7, "001-01", draft=True))
    assert shop.one()["state"] == "waiting"


@pytest.mark.parametrize(
    "servo, review, words",
    [
        ("FAILURE", "SUCCESS", ("failed", "passed")),
        ("SUCCESS", "PENDING", ("passed", "pending")),
        ("", None, ("pending", "not run")),
        (None, "ERROR", ("not run", "no verdict")),
        ("CANCELLED", "SUCCESS", ("cancelled", "passed")),
    ],
)
def test_the_two_checks_and_no_call_to_merge_what_hasnt_passed(shop, servo, review, words):
    shop.log(*built(0, "001-01", 7))
    shop.gh(pr(7, "001-01", servo=servo, review=review))
    assert tuple(shop.one()["checks"].values()) == words
    text = shop.text()
    assert f"servo {words[0]}, servo-review {words[1]}" in text and "merge it" not in text


def test_the_last_run_of_a_check_counts(shop):
    shop.log(*built(0, "001-01", 7))
    old = dict(
        pr(7, "001-01", servo="FAILURE")["statusCheckRollup"][0], startedAt="2026-03-01T22:00:00Z"
    )
    pull = pr(7, "001-01")
    pull["statusCheckRollup"].append(old)
    shop.gh(pull)
    assert shop.one()["checks"]["servo"] == "passed"


def test_an_earlier_attempt_doesnt_count(shop):
    shop.log(
        *built(0, "001-01", 7, last="stuck"),
        ev(90, "001-01", "claim", base="c"),
        *run(91, "001-01", 1, 1),
    )
    shop.gh(pr(7, "001-01", "CLOSED"))
    assert (shop.one()["state"], shop.one()["pr"], shop.one()["tries"]) == ("open", None, 2)
    later = pr(9, "001-01", draft=True, createdAt=at(102).isoformat().replace("+00:00", "Z"))
    shop.gh(later, pr(7, "001-01", "CLOSED"))
    assert (shop.one()["state"], shop.one()["pr"]) == ("open", f"{URL}9")


def test_the_logged_pull_request_counts_though_this_computers_clock_is_ahead(shop):
    shop.log(*built(60, "001-01", 7))
    shop.gh(merged(7, "001-01"))
    assert shop.one()["state"] == "merged"


def test_a_pull_request_that_the_log_doesnt_know(shop):
    shop.log(*built(0, "001-01", 7))
    shop.gh(pr(7, "001-01"), pr(8, "002-01"))
    other = shop.data()["slices"][1]
    assert (other["slice"], other["state"], other["tries"], other["cost"]) == (
        "002-01",
        "waiting",
        None,
        None,
    )
    line = "002-01: not in this clone's log, so its tries and cost aren't known"
    assert f"  - {line}\n" in shop.text()


def test_a_pull_request_that_github_doesnt_show(shop):
    shop.log(*built(0, "001-01", 7))
    shop.gh()
    assert shop.one()["state_from"] == "log" and "001-01: GitHub doesn't show" in shop.text()


@pytest.mark.parametrize(
    "answer, why",
    [
        ({"raw": "", "code": 4, "err": "please run:  gh auth login\nmore\n"}, "gh auth login"),
        ({"raw": "", "code": 1, "err": "error connecting to api.github.com\n"}, "error connecting"),
        ({"raw": "<html>"}, "can't be read"),
        ({"raw": '{"a": 1}'}, "can't be read"),
        ({"raw": '[{"number": 1}]'}, "can't be read"),
        ({"raw": json.dumps([pr(7, "001-01", "CLOSED", closedAt=None)])}, "can't be read"),
    ],
)
def test_without_github_the_log_is_enough(shop, answer, why):
    shop.log(*built(0, "001-01", 7))
    shop.gh(**answer)
    data = shop.data()
    assert (data["github"], data["slices"][0]["state"], data["slices"][0]["state_from"]) == (
        False,
        "waiting",
        "log",
    )
    text = report.text(data)
    assert why in text and "by the log" in text
    assert run_gauge("report", cwd=shop.path).returncode == 0


def test_without_gh_installed(shop, monkeypatch):
    shop.log(*built(0, "001-01", 7))
    monkeypatch.setattr(report, "GH", "gh-is-not-here")
    assert "isn't installed" in shop.text()


def test_without_a_log(shop):
    missing = (
        "there is no log of hopper in this clone (hopper keeps it in the clone where it runs)"
    )
    out = run_gauge("report", cwd=shop.path)
    assert (out.returncode, out.stdout) == (2, "")
    assert out.stderr == (
        f"gauge: {missing}, and GitHub doesn't answer: "
        "To get started with GitHub CLI, please run:  gh auth login\n"
    )
    shop.gh(pr(8, "002-01"))
    out = run_gauge("report", cwd=shop.path)
    assert out.returncode == 0 and "002-01" in out.stdout
    assert f"  - {missing}, so tries and costs aren't known\n" in out.stdout
    assert f"{missing}, so tries and costs aren't known" in shop.data()["not_known"]
    assert not (shop.path / ".git/hopper").exists()


# What the review found, by logs that hopper's own code wrote


VOID = {"cost": 0, "void": True}


def test_a_worker_that_never_started_isnt_a_failed_try(shop):
    shop.log(CLAIM, *run(1, "001-01", 1, **VOID))
    assert shop.one()["state"] == "open"
    text = shop.text()
    assert "the last worker didn't start; `hopper run` says why" in text and "failed" not in text
    shop.log(CLAIM, *FAILED, *run(20, "001-01", 2, **VOID))
    row, text = shop.one(), shop.text()
    assert (row["tries"], row["reason"]) == (1, "nothing was committed")
    assert "the last worker didn't start; `hopper run` says why" in text
    assert "try 1 has failed" in text and "try 2" not in text


LOST = [ev(100, "001-01", "claim"), ev(101, "001-01", "lost", reason="claimed by another computer")]


@pytest.mark.parametrize("pulls, state", [((), "open"), ((9,), "waiting")])
def test_a_slice_lost_to_another_computer_has_no_known_cost(shop, pulls, state):
    shop.log(*LOST)
    shop.gh(*(pr(n, "001-01", createdAt="2026-03-01T23:50:00Z") for n in pulls))
    data = shop.data()
    [row] = data["slices"]
    assert (row["state"], row["tries"], row["cost"], row["reason"]) == (state, None, None, None)
    assert (data["cost"]["total"]["usd"], data["cost"]["total"]["complete"]) == (None, False)
    text = report.text(data)
    assert "$0" not in text and "tries: 0" not in text and "001-01: another computer has it" in text


def test_what_this_computer_spent_on_a_lost_slice_is_at_least(shop):
    shop.log(*built(0, "001-01", 7, last="stuck"), *LOST)
    shop.gh(pr(7, "001-01", "CLOSED", closedAt="2026-03-01T23:00:00Z"))
    row = shop.one()
    assert (row["state"], row["pr"], row["tries"]) == ("open", None, 1)
    assert (row["cost"]["total"]["usd"], row["cost"]["total"]["complete"]) == (1.25, False)
    text = shop.text()
    assert "tries: 1, at least $1.00; reviews: 1, at least $0.25" in text
    assert "Cost: at least $1.25" in text


def test_a_newer_pull_request_than_the_logged_one_is_another_computers(shop):
    shop.log(*built(0, "001-01", 7, last="stuck"))
    shop.gh(pr(7, "001-01", "CLOSED"), pr(9, "001-01", createdAt="2026-03-01T23:50:00Z"))
    row = shop.one()
    assert (row["state"], row["pr"], row["reason"]) == ("waiting", f"{URL}9", None)
    assert not row["cost"]["total"]["complete"]


STUCK = [*built(0, "001-01", 7)[:-2], ev(26, "001-01", "failed", reason="it is wrong"),
         ev(27, "001-01", "stuck", reason="it is wrong")]  # fmt: skip


@pytest.mark.parametrize("draft, labels, review, state", [
    (False, [], "SUCCESS", "waiting"), (False, ["stuck"], "SUCCESS", "waiting"),
    (True, [], "SUCCESS", "open"), (False, ["stuck"], "FAILURE", "stuck"),
    (True, ["stuck"], "FAILURE", "stuck"), (True, ["stuck"], "SUCCESS", "stuck"),
])  # fmt: skip
def test_only_the_label_on_github_makes_a_pull_request_stuck(shop, draft, labels, review, state):
    shop.log(*STUCK)
    shop.gh(pr(7, "001-01", draft=draft, labels=labels, review=review))
    text = shop.text()
    assert shop.one()["state"] == state
    assert ("delete the branch" in text) == (state == "stuck" and review == "FAILURE")
    assert ("it is wrong" in text) == (state == "stuck")
    assert ("every try has failed" in text) == (state == "stuck")  # there can be four


def test_a_decision_that_the_owner_built_on_is_no_longer_one(shop):
    shop.log(CLAIM, ev(12, "001-01", "stopped", pr=f"{URL}7", pull=7))
    shop.gh(pr(7, "001-01"))
    assert not shop.one()["decision"] and "merge it or close it" in shop.text()


def test_the_limit_counts_all_that_github_gave(shop, monkeypatch):
    monkeypatch.setattr(report, "LIMIT", 2)
    shop.log(*built(0, "001-01", 7))
    shop.gh(pr(7, "001-01"), pr(8, "009-09", isCrossRepository=True))
    assert "only the latest 2 pull requests" in shop.text()


@pytest.mark.parametrize("pull", [
    merged(7, "001-01", labels=["decision"]),
    pr(7, "001-01", "CLOSED", closedAt="2026-03-02T06:30:00Z"),
])  # fmt: skip
def test_after_a_merged_decision_or_a_closed_one_the_branch_is_in_the_way(shop, pull):
    shop.log(*built(0, "001-01", 7))
    shop.gh(pull)
    assert "delete the branch hopper/001-01" in shop.one()["next"]
    shop.gh(merged(7, "001-01"))
    assert shop.one()["next"] is None


def test_since_says_how_many_runs_it_leaves_out_and_counts_from_the_minute_on(shop):
    shop.log(*built(0, "001-01", 7, last="merged"))
    assert shop.data()["earlier_runs"] == 0 and "earlier" not in shop.text()
    at_start = shop.data(since=at(0))
    assert (at_start["slices"][0]["tries"], at_start["earlier_runs"]) == (1, 0)
    data = shop.data(since=at(0) + timedelta(seconds=1))
    assert (data["slices"][0]["tries"], data["earlier_runs"]) == (0, 1)
    assert "earlier and aren't counted: 1" in report.text(data)
    assert len(shop.data(since=at(26))["slices"]) == 1  # merged at that moment
    data = shop.data(since=at(27))
    assert (data["slices"], data["earlier_runs"]) == ([], 2)


@pytest.mark.parametrize("more, complete", [
    ({}, True), ({"cost": 1}, False), ({"run": "x"}, False), ({"cap": 2}, False),
])  # fmt: skip
def test_an_unknown_kind_that_may_be_a_run_makes_the_sum_at_least(shop, more, complete):
    shop.log(*built(0, "001-01", 7), ev(40, "001-01", "begin", **more))
    assert shop.data()["cost"]["total"]["complete"] == complete


def test_an_unknown_kind_without_a_slice_isnt_unreadable(shop):
    shop.log(*built(0, "001-01", 7), ev(40, None, "over", reason="the day's limit"))
    data = shop.data()
    assert (data["unreadable_lines"], data["unknown_kinds"]) == (0, {"over": 1})


def test_a_check_that_is_queued_again_hasnt_passed(shop):
    shop.log(*built(0, "001-01", 7))
    pull, queued = pr(7, "001-01"), {"__typename": "CheckRun", "name": "servo", "conclusion": ""}
    queued.update(status="QUEUED", startedAt="0001-01-01T00:00:00Z")
    pull["statusCheckRollup"].append(queued)
    shop.gh(pull)
    assert shop.one()["checks"]["servo"] == "pending"


# hopper logs why a run ended early, and a pull request that somebody else closed or merged


LIMIT_REACHED = "the day's limit: $8.60 of $10.00 is used\nand the next run may cost $1.50"


def test_a_run_that_ended_early_is_told_near_the_top(shop):
    shop.log(*built(0, "001-01", 7), ev(40, None, "ended", reason=LIMIT_REACHED))
    data = shop.data()
    assert data["stopped_early"] == {"at": at(40).astimezone().isoformat(), "reason": LIMIT_REACHED}
    assert (data["unreadable_lines"], data["unknown_kinds"]) == (0, {})
    assert data["cost"]["total"]["complete"] and [s["slice"] for s in data["slices"]] == ["001-01"]
    when = f"{at(40).astimezone():%Y-%m-%d %H:%M}"
    third = report.text(data).split("\n")[2]
    assert third == f"hopper stopped early at {when}: {LIMIT_REACHED}".replace("\n", "; ")
    assert "hopper stopped early" in shop.text(since=at(500))


def test_only_the_last_early_end_counts_and_only_if_no_work_came_after_it(shop):
    first, last = (ev(m, None, "ended", reason=f"no login {m}") for m in (30, 40))
    shop.log(*built(0, "001-01", 7), first, last, "{torn", ev(41, "001-01", "paused"))
    text = shop.text()
    assert "no login 40" in text and "no login 30" not in text
    shop.log(first, *built(50, "001-01", 7))
    assert shop.data()["stopped_early"] is None and "stopped early" not in shop.text()


def test_an_early_end_alone_or_without_a_reason(shop):
    shop.log(ev(40, None, "ended", reason="\x1b[2Jno servo.json"))
    assert "no servo.json" in shop.text() and "\x1b" not in shop.text()
    shop.log(ev(40, None, "ended"))
    assert "no reason given" in shop.text()


CLOSED = [*built(0, "001-01", 7)[:-2], ev(300, "001-01", "closed")]


def test_a_slice_that_the_log_has_as_closed(shop):
    shop.log(*CLOSED)
    row = shop.one()
    assert (row["state"], row["state_from"]) == ("closed", "log")
    assert "delete the branch hopper/001-01" in row["next"] and "by the log alone" in shop.text()
    assert shop.data(since=at(301))["slices"] == []
    shop.gh(pr(7, "001-01", draft=True))  # opened again
    assert shop.one()["state"] == "open" and "hopper is done with" in shop.text()


@pytest.mark.parametrize("before, minutes, by_hopper", [
    ("reviewed", 26, True), ("reviewed", 200, False), ("pr", 26, False),
])  # fmt: skip
def test_hopper_also_logs_merges_that_werent_its_own(shop, before, minutes, by_hopper):
    lines = [x for x in built(0, "001-01", 7) if x["what"] not in ("ready", "reviewed")]
    shop.log(
        *lines, ev(25, "001-01", before, pr=f"{URL}7", pull=7), ev(minutes, "001-01", "merged")
    )
    assert shop.one()["merged_by_hopper"] is None and "by hopper" not in shop.text()
    shop.gh(merged(7, "001-01", when=at(26).isoformat()))
    assert shop.one()["merged_by_hopper"] is by_hopper
    assert ("by hopper" in shop.text(), "by owner" in shop.text()) == (by_hopper, not by_hopper)


# 026-02: an empty answer to the search is asked again, without the search (ADR-0026).

UNSEEN = "GraphQL: Could not resolve to a Repository with the name 'acme/shop'. (repository)"


def two_answers(shop, search="[]", plain="[]", code=0, err=""):
    """A stand-in for `gh` that tells the search from the plain call, and notes each call."""
    where = shop.path.parent
    for name, content in (("gh-search", search), ("gh-plain", plain), ("gh-why", err)):
        write(where, name, content)
    stub = write(
        where,
        "bin/gh",
        f"#!/bin/sh\necho \"$@\" >> '{shop.calls}'\n"
        f"echo \"$GH_PROMPT_DISABLED:$(cat)\" >> '{where}/gh-asked'\n"
        f"case \"$*\" in *--search*) cat '{where}/gh-search'; exit 0;; esac\n"
        f"cat '{where}/gh-plain'\ncat '{where}/gh-why' >&2\nexit {code}\n",
    )
    stub.chmod(0o755)


@pytest.mark.parametrize("on_github", [True, False])
def test_an_empty_list_is_asked_again_without_the_search(shop, on_github):
    if not on_github:
        git(shop.path, "remote", "remove", "origin")
    two_answers(shop)
    shop.data()
    first, second = shop.calls.read_text().splitlines()
    repo = "-R acme/shop " if on_github else ""
    assert "--search head:hopper/" in first
    assert second == f"pr list {repo}--state all --limit 1 --json number"
    assert (shop.path.parent / "gh-asked").read_text() == "1:\n1:\n"


def test_a_repository_that_gh_cant_see_isnt_reported_as_empty(shop):
    two_answers(shop, plain="", code=1, err=f"{UNSEEN}\nMore words\n")
    shop.log(*built(0, "001-01", 7))
    data = shop.data()
    assert data["github"] is False
    assert data["slices"][0]["state_from"] == "log"
    unknown = [f"GitHub: {UNSEEN}", "what was merged or closed since hopper ended"]
    assert data["not_known"] == unknown
    words = report.text(data)
    assert "(by the log alone)" in words and "doesn't show its pull request" not in words


def test_a_repository_that_gh_cant_see_and_no_log_exits_2(shop):
    two_answers(shop, plain="", code=1, err=f"{UNSEEN}\nMore words\n")
    done = run_gauge("report", cwd=shop.path)
    assert (done.returncode, done.stdout) == (2, "")
    assert f"GitHub doesn't answer: {UNSEEN}\n" in done.stderr


@pytest.mark.parametrize("plain", ["[]", '[{"number": 3}]', "", "<html>"])
def test_if_the_second_call_succeeds_all_is_as_before(shop, plain):
    two_answers(shop, plain=plain, err="a warning\n")
    data = shop.data()
    assert data["github"] is True and "Nothing from hopper." in report.text(data)
    shop.log(*built(0, "001-01", 7))
    assert shop.data()["not_known"] == ["001-01: GitHub doesn't show its pull request"]


@pytest.mark.parametrize(
    "search", ["<html>", "{}", [pr(7, "001-01")], [pr(7, "001-01", isCrossRepository=True)]]
)
def test_no_second_call_for_an_answer_that_isnt_an_empty_list(shop, search):
    two_answers(shop, search if isinstance(search, str) else json.dumps(search))
    shop.log(*built(0, "001-01", 7))
    shop.data()
    assert len(shop.calls.read_text().splitlines()) == 1


# spec 026-05: every check counts against "merge it", not only servo's two


def other_run(conclusion="FAILURE", name="conventional-commit", **more):
    return {"__typename": "CheckRun", "name": name, "workflowName": "PR Title",
            "status": "COMPLETED", "conclusion": conclusion,
            "startedAt": "2026-03-01T22:30:00Z", **more}


def with_checks(shop, *others, **more):
    pull = pr(7, "001-01", **more)
    pull["statusCheckRollup"] += others
    shop.log(*built(0, "001-01", 7))
    shop.gh(pull)
    return shop.one()


def test_a_failed_check_besides_servos_keeps_merge_it_away(shop):
    one = with_checks(shop, other_run())
    assert one["next"] == "look at it first: not every check has passed"
    assert one["detail"] == "ready for review, but not every check has passed"
    assert "servo passed, servo-review passed, conventional-commit failed" in shop.text()


def test_a_pending_commit_status_keeps_merge_it_away(shop):
    one = with_checks(shop, {"__typename": "StatusContext", "context": "deploy",
                             "state": "PENDING"})
    assert one["other_checks"] == [{"name": "deploy", "workflow": None, "result": "pending"}]
    assert "merge it" not in shop.text()


def test_of_another_check_only_the_newest_counts_and_an_unstarted_one_is_newest(shop):
    old = other_run(startedAt="2026-03-01T22:00:00Z")
    assert with_checks(shop, other_run("SUCCESS"), old)["other_checks"] == []
    waiting = other_run("", status="WAITING", startedAt=None)
    [found] = with_checks(shop, waiting, other_run("SUCCESS"))["other_checks"]
    assert found["result"] == "pending"


def test_at_100_checks_or_without_any_list_they_arent_known(shop):
    many = [other_run("SUCCESS", f"job {n}") for n in range(98)]
    one = with_checks(shop, *many)
    assert (one["checks_complete"], one["next"]) == (False, "look at it on GitHub first")
    shop.gh(pr(7, "001-01", statusCheckRollup=None))
    one = shop.one()
    assert one["checks"] == {"servo": "not known", "servo-review": "not known"}
    assert (one["other_checks"], one["checks_complete"]) == (None, False)
    assert "001-01: GitHub's answer doesn't have its checks" in shop.text()


def test_the_log_alone_doesnt_say_merge_it_outright(shop):
    shop.log(*built(0, "001-01", 7))
    assert shop.one()["next"].startswith("see on GitHub whether every check has passed")


def test_a_new_name_is_shown_also_for_a_check_that_is_not_there(shop):
    """servo's checks have new names since 027. A queued one, without a start, is the newest."""
    pull = pr(7, "001-01")
    old = pull["statusCheckRollup"][0]
    pull["statusCheckRollup"] = [old, {**old, "name": "servo-tests-and-rules", "status": "QUEUED",
                                       "conclusion": "", "startedAt": None}]
    shop.log(*built(0, "001-01", 7))
    shop.gh(pull)
    assert shop.one()["checks"] == {"servo": "pending", "servo-review": "not run"}
    assert "servo-tests-and-rules pending, servo-code-review not run" in shop.text()


# 028-01: the remarks of servo's review

RECORD = {"commit": "b" * 64, "round": 6, "verdict": "pass", "blockers": [], "remarks": ["r"]}


def review(record=RECORD, author="Owner", tail=" -->"):
    return {"author": {"login": author}, "body": f"<!-- servo-review {json.dumps(record)}{tail}"}


def rules(shop, content='{"owners": ["owner"]}'):
    write(shop.path, "servo.json", content)
    git(shop.path, "add", "servo.json")
    git(shop.path, "commit", "-q", "-m", "x")
    git(shop.path, "update-ref", "refs/remotes/origin/main", "HEAD")


def test_the_remarks_of_the_last_review_that_counts(shop):
    rules(shop)
    later = review({**RECORD, "remarks": ["not counted"]}, "mallory")
    shop.gh(merged(7, "001-01", comments=[review(), later]))
    assert shop.one()["remarks"] == ["r"]
    assert "\n      remark: r\n" in shop.text()


@pytest.mark.parametrize(
    "comment",
    [
        review(tail=""),
        review({**RECORD, "commit": "b" * 39}),
        review({**RECORD, "round": True}),
        {"author": None, "body": "<!-- servo-review " + "[" * 100000},
        {"author": None, "body": '<!-- servo-review {"a":' + "[" * 100000},
    ],
)
def test_a_comment_that_is_no_record_is_passed_over(shop, comment):
    rules(shop)
    shop.gh(merged(7, "001-01", comments=[comment]))
    assert shop.one()["remarks"] is None and "remarks" not in str(shop.data()["not_known"])


def test_a_file_in_the_folder_does_not_say_whose_reviews_count(shop):
    write(shop.path, "servo.json", '{"owners": ["owner"]}')
    shop.gh(merged(7, "001-01", comments=[review()]))
    assert shop.one()["remarks"] is None and "origin/main" in str(shop.data()["not_known"])


def test_half_a_character_in_a_remark_does_not_end_the_report(shop):
    rules(shop)
    shop.gh(merged(7, "001-01", comments=[review({**RECORD, "remarks": ["a\ud800b"]})]))
    assert "remark: a b" in shop.text()
    out = run_gauge("report", "--json", cwd=shop.path)
    assert out.returncode == 0 and json.loads(out.stdout)["slices"][0]["remarks"]

"""026-05: a failed or running check of any kind keeps "merge it" away. All data is made up."""

from pathlib import Path

import pytest

FIELDS = ("number,url,title,state,isDraft,isCrossRepository,headRefName,labels,createdAt,"
          "closedAt,mergedAt,mergedBy,statusCheckRollup")
READY = "ready for review"
NOT_PASSED = (f"{READY}, but not every check has passed",
              "look at it first: not every check has passed")
UNKNOWN = f"{READY}, but not every check is known", "look at it on GitHub first"
MERGE = READY, "merge it or close it"
STOPS = "001-01: GitHub's answer stops at 100 checks, so there may be more"
LACKS = "001-01: GitHub's answer doesn't have its checks"
STUCK = [{"name": "stuck"}]


def run(name="conventional-commit", conclusion="FAILURE", at="12:30", workflow="PR Title", **more):
    """A check run, as `gh` gives it."""
    return {"__typename": "CheckRun", "name": name, "workflowName": workflow,
            "status": "COMPLETED" if conclusion else "IN_PROGRESS", "conclusion": conclusion,
            "startedAt": f"2026-03-01T{at}:00Z", "completedAt": f"2026-03-01T{at}:30Z",
            "detailsUrl": "https://example.com/1", **more}


def status(name="deploy", state="FAILURE", at="12:30", **more):
    """A commit status, as `gh` gives it."""
    return {"__typename": "StatusContext", "context": name, "state": state,
            "startedAt": f"2026-03-01T{at}:00Z", "targetUrl": "", **more}


def bad(name="conventional-commit", result="failed", workflow="PR Title"):
    return {"name": name, "workflow": workflow, "result": result}


@pytest.fixture
def ask(shop):
    """The slice in `--json`, if its pull request has these checks besides servo's two."""
    def ask(*others, own=True, **more):
        pull = shop.pull(7, "001-01")
        checks = (pull["statusCheckRollup"] if own else []) + list(others)
        shop.log(*shop.built())
        shop.answers("search", [{**pull, "statusCheckRollup": checks, **more}])
        [found] = shop.json("report")["slices"]
        return found
    return ask


def says(found):
    return found["detail"], found["next"]


def line(shop, start="servo "):
    """The one line of the text that has the checks."""
    [found] = [x.strip() for x in shop.gauge("report").stdout.splitlines()
               if x.strip().startswith(start)]
    return found


# 1: which results count

@pytest.mark.parametrize("check", [
    *(run(conclusion=x) for x in ("SUCCESS", "SKIPPED", "NEUTRAL")), status(state="SUCCESS")])
def test_1_a_check_that_is_fine_isnt_named(shop, ask, check):
    found = ask(check)
    assert (found["other_checks"], says(found)) == ([], MERGE)
    assert line(shop) == "servo passed, servo-review passed"


@pytest.mark.parametrize("conclusion, result", [
    ("FAILURE", "failed"), ("TIMED_OUT", "timed out"), ("CANCELLED", "cancelled"),
    ("ACTION_REQUIRED", "action required"), ("STARTUP_FAILURE", "startup failure"),
    ("STALE", "stale"), ("SOMETHING_NEW", "something new")])
def test_1_and_3_a_check_run_that_isnt_fine(shop, ask, conclusion, result):
    found = ask(run(conclusion=conclusion))
    assert found["other_checks"] == [bad(result=result)]
    assert (found["state"], says(found)) == ("waiting", NOT_PASSED)
    assert line(shop) == f"servo passed, servo-review passed, conventional-commit {result}"


@pytest.mark.parametrize("word", ["QUEUED", "IN_PROGRESS", "WAITING", "PENDING", "REQUESTED"])
def test_1_and_3_a_check_run_that_isnt_over(ask, word):
    found = ask(run(conclusion="", status=word))
    assert found["other_checks"] == [bad(result="pending")]
    assert (found["state"], says(found)) == ("waiting", NOT_PASSED)


@pytest.mark.parametrize("state, result", [
    ("FAILURE", "failed"), ("ERROR", "error"), ("PENDING", "pending"), ("EXPECTED", "pending")])
def test_1_and_3_a_commit_status_that_isnt_fine(shop, ask, state, result):
    found = ask(status(state=state))
    assert found["other_checks"] == [bad("deploy", result, None)]
    assert (found["state"], says(found)) == ("waiting", NOT_PASSED)
    assert line(shop) == f"servo passed, servo-review passed, deploy {result}"


def test_1_a_name_that_only_looks_like_servos_is_another_check(ask):
    found = ask(run("servo-review"), status("servo"), run("servo (3.9)"))
    assert {(x["name"], x["workflow"]) for x in found["other_checks"]} == {
        ("servo-review", "PR Title"), ("servo", None), ("servo (3.9)", "PR Title")}
    assert found["checks"] == {"servo": "passed", "servo-review": "passed"}


# 2: the newest

@pytest.mark.parametrize("turn", [1, -1])
def test_2_only_the_newest_counts(ask, turn):
    old, new = run(at="12:10"), run(conclusion="SUCCESS", at="12:40")
    found = ask(*[old, new][::turn])
    assert (found["other_checks"], says(found)) == ([], MERGE)
    found = ask(*[run(conclusion="SUCCESS", at="12:10"), run(at="12:40")][::turn])
    assert (found["other_checks"], says(found)) == ([bad()], NOT_PASSED)
    found = ask(*[status(at="12:10"), status(state="SUCCESS", at="12:40")][::turn])
    assert (found["other_checks"], says(found)) == ([], MERGE)


@pytest.mark.parametrize("turn", [1, -1])
@pytest.mark.parametrize("start", ["", None, "0001-01-01T00:00:00Z"])
@pytest.mark.parametrize("word", ["QUEUED", "WAITING"])
def test_2_one_that_hasnt_started_is_the_newest(ask, start, word, turn):
    again = run(conclusion="", status=word, startedAt=start)
    found = ask(*[run(conclusion="SUCCESS"), again][::turn])
    assert (found["other_checks"], says(found)) == ([bad(result="pending")], NOT_PASSED)


@pytest.mark.parametrize("turn", [1, -1])
def test_2_a_job_of_the_same_name_in_two_workflows_is_two_checks(ask, turn):
    found = ask(*[run("test", at="12:10", workflow="CI"),
                  run("test", "SUCCESS", "12:40", "Nightly")][::turn])
    assert (found["other_checks"], says(found)) == ([bad("test", workflow="CI")], NOT_PASSED)


@pytest.mark.parametrize("turn", [1, -1])
def test_2_a_run_and_a_status_of_the_same_name_are_two_checks(ask, turn):
    found = ask(*[status("scan", at="12:10"),
                  run("scan", "SUCCESS", "12:40", workflow="")][::turn])
    assert (found["other_checks"], says(found)) == ([bad("scan", workflow=None)], NOT_PASSED)


# 3: the words

def test_3_every_one_is_named_after_servos_two(shop, ask):
    found = ask(run(), run("test (3.9)", "SUCCESS", workflow="CI"), status(state="PENDING"),
                run("test (3.12)", "", workflow="CI"))
    assert len(found["other_checks"]) == 3
    first, second, *rest = line(shop).split(", ")
    assert (first, second) == ("servo passed", "servo-review passed")
    assert sorted(rest) == ["conventional-commit failed", "deploy pending", "test (3.12) pending"]
    text = shop.gauge("report").stdout
    assert "merge it" not in text and f"      {NOT_PASSED[0]}\n" in text
    assert f"      next: {NOT_PASSED[1]}\n" in text


def test_3_the_same_words_if_only_one_of_servos_hasnt_passed(ask):
    found = ask(run("servo", "FAILURE", "12:50", "servo"))
    assert found["checks"] == {"servo": "failed", "servo-review": "passed"}
    assert (found["state"], found["other_checks"], says(found)) == ("waiting", [], NOT_PASSED)


def test_3_a_draft_shows_them_too(shop, ask):
    ask(run(), isDraft=True)
    shop.log(*shop.built()[:4])  # up to the pull request
    [found] = shop.json("report")["slices"]
    assert (found["state"], found["other_checks"]) == ("open", [bad()])
    assert line(shop) == "servo passed, servo-review passed, conventional-commit failed"


@pytest.mark.parametrize("state", ["MERGED", "CLOSED"])
def test_3_one_that_is_over_doesnt(shop, ask, state):
    over = "2026-03-02T12:00:00Z"
    found = ask(run(), state=state, closedAt=over, mergedAt=over if state == "MERGED" else None)
    assert (found["state"], found["other_checks"]) == (state.lower(), [bad()])
    assert "conventional-commit" not in shop.gauge("report").stdout


def test_3_if_all_are_fine_the_report_is_as_today(shop, ask):
    ask()
    before = shop.gauge("report").stdout.split("\n")[1:]  # the first line has the time
    ask(run(conclusion="SUCCESS"), status(state="SUCCESS"))
    assert shop.gauge("report").stdout.split("\n")[1:] == before
    assert f"      {READY}\n" in "\n".join(before)


# 4: the label `stuck`

def test_4_a_stuck_draft_with_a_failed_check_isnt_to_be_merged(shop, ask):
    found = ask(run(), isDraft=True, labels=STUCK)
    assert (found["state"], says(found)) == ("stuck", ("every try has failed", NOT_PASSED[1]))
    assert "merge it" not in shop.gauge("report").stdout


def test_4_one_that_the_owner_has_marked_ready_isnt_stuck_again(ask):
    found = ask(run(), labels=STUCK)
    assert (found["state"], says(found)) == ("waiting", NOT_PASSED)


def test_4_without_a_failed_check_stuck_is_as_today(ask):
    found = ask(isDraft=True, labels=STUCK)
    assert found["state"] == "stuck" and found["next"].endswith("mark it ready and merge it, "
                                                                "or close it")
    found = ask(run("servo", "FAILURE", "12:50", "servo"), run(), labels=STUCK)
    assert found["state"] == "stuck" and found["next"].startswith("take it over, or delete")


# 5: what the answer doesn't have

def many(count, **more):
    return [run(f"job {n}", "SUCCESS", workflow="CI", **more) for n in range(count)]


def test_5_99_checks_are_all(shop, ask):
    found = ask(*many(97))
    assert (says(found), found["checks_complete"]) == (MERGE, True)
    assert shop.json("report")["not_known"] == []


@pytest.mark.parametrize("count", [98, 120])
def test_5_with_100_there_may_be_more(shop, ask, count):
    found = ask(*many(count))
    assert (found["state"], says(found)) == ("waiting", UNKNOWN)
    assert (found["other_checks"], found["checks_complete"]) == ([], False)
    assert shop.json("report")["not_known"] == [STOPS]
    text = shop.gauge("report").stdout
    assert f"  - {STOPS}\n" in text and "merge it" not in text


def test_5_with_100_a_failed_one_is_still_named(ask):
    found = ask(*many(98), run())
    assert (found["other_checks"], found["checks_complete"]) == ([bad()], False)
    assert says(found) == NOT_PASSED


def test_5_with_100_servos_checks_may_be_among_the_rest(ask):
    found = ask(*many(100), own=False)
    assert found["checks"] == {"servo": "not known", "servo-review": "not known"}
    assert says(found) == UNKNOWN


def test_5_an_answer_without_checks(shop, ask):
    found = ask(statusCheckRollup=None)
    assert found["checks"] == {"servo": "not known", "servo-review": "not known"}
    assert (found["other_checks"], found["checks_complete"]) == (None, False)
    assert (found["state"], says(found)) == ("waiting", UNKNOWN)
    assert shop.json("report")["not_known"] == [LACKS]
    assert "merge it" not in shop.gauge("report").stdout


@pytest.mark.parametrize("checks", [None, many(100)])
def test_5_a_stuck_draft_and_one_that_is_over(shop, ask, checks):
    both = shop.pull(7, "001-01")["statusCheckRollup"]
    found = ask(statusCheckRollup=checks and both + checks, isDraft=True, labels=STUCK)
    assert found["state"] == "stuck"
    if checks:
        assert found["next"] == UNKNOWN[1]
    else:  # nothing says that servo's two have passed
        assert found["next"].startswith("take it over, or delete")
    over = "2026-03-02T12:00:00Z"
    found = ask(statusCheckRollup=checks, state="MERGED", closedAt=over, mergedAt=over)
    assert found["state"] == "merged" and shop.json("report")["not_known"] == []


def test_5_no_checks_at_all_is_as_today(shop, ask):
    found = ask(own=False)
    assert found["checks"] == {"servo": "not run", "servo-review": "not run"}
    assert (found["other_checks"], found["checks_complete"]) == ([], True)
    assert says(found) == NOT_PASSED and shop.json("report")["not_known"] == []


def test_5_an_entry_of_another_kind_cant_be_read(shop, ask):
    found = ask({"__typename": "Surprise", "name": "x", "context": "x", "status": "COMPLETED",
                 "conclusion": "SUCCESS", "state": "SUCCESS", "startedAt": "2026-03-01T12:30:00Z"})
    assert found["state_from"] == "log" and found["next"] != MERGE[1]
    assert "GitHub: the answer of `gh` can't be read" in shop.json("report")["not_known"]


# 6: the log alone

@pytest.mark.parametrize("code", [1, 0])
def test_6_the_log_alone_doesnt_know_the_checks(shop, code):
    shop.log(*shop.built())
    shop.answers("search", "", "no network", 1) if code else shop.answers("search", [])
    [found] = shop.json("report")["slices"]
    assert (found["state"], found["state_from"], found["detail"]) == ("waiting", "log", READY)
    assert found["next"] == ("see on GitHub whether every check has passed, "
                             "then merge it or close it")
    assert (found["checks"], found["other_checks"], found["checks_complete"]) == (None,) * 3


# 7: `--json`

def test_7_the_fields_of_today_stay(ask):
    found = ask(run(), run("scan", "FAILURE", workflow=""))
    assert set(found) - {"remarks"} == {  # that one is new with 028-01
        "slice", "title", "state", "state_from", "decision", "detail", "next", "reason", "pr",
        "checks", "merged_by", "merged_by_hopper", "merged_at", "tries", "cost", "other_checks",
        "checks_complete"}
    assert found["checks"] == {"servo": "passed", "servo-review": "passed"}
    assert sorted(found["other_checks"], key=lambda x: x["name"]) == [
        bad(), bad("scan", workflow=None)]
    assert found["checks_complete"] is True


# 8: the question to GitHub

@pytest.mark.parametrize("others", [(), (run(),), many(100)])
def test_8_gauge_asks_the_same_as_today(shop, ask, others):
    ask(*others)
    [call] = shop.calls()
    asked, fields = call.split(" --json ")
    assert asked == "pr list -R acme/shop --state all --search head:hopper/ --limit 200"
    assert set(fields.split(",")) - {"baseRefName", "comments"} == set(FIELDS.split(","))  # 028-01


# 9: README

def test_9_the_readme_names_the_fields():
    readme = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
    [section] = [x for x in readme.split("\n## ") if x.startswith("`gauge report`")]
    assert "`other_checks`" in section and "`checks_complete`" in section

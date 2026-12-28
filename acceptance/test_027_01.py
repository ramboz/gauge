"""027-01: servo's two checks under their old and their new names. All data is made up."""

import pytest

OLD, NEW = ("servo", "servo-review"), ("servo-tests-and-rules", "servo-code-review")
MERGE = "ready for review", "merge it or close it"


def run(name, result="SUCCESS", at="12:20"):
    return {"__typename": "CheckRun", "name": name, "workflowName": "x", "status": "COMPLETED",
            "conclusion": result, "startedAt": f"2026-03-01T{at}:00Z"}


def status(name, result="SUCCESS", at="12:21"):
    return {"__typename": "StatusContext", "context": name, "state": result,
            "startedAt": f"2026-03-01T{at}:00Z"}


@pytest.fixture
def ask(shop):
    """The slice in `--json`, and the line of the text that has the checks."""
    def ask(*checks):
        shop.log(*shop.built())
        shop.answers("search", [shop.pull(7, "001-01", statusCheckRollup=list(checks))])
        [found] = shop.json("report")["slices"]
        [line] = [x.strip() for x in shop.gauge("report").stdout.splitlines()
                  if x.strip().startswith(("servo ", "servo-"))]
        return found, line
    return ask


@pytest.mark.parametrize("first, second", [OLD, NEW, (OLD[0], NEW[1]), (NEW[0], OLD[1])])
def test_1_to_4_both_pairs(ask, first, second):
    found, line = ask(run(first), status(second))
    assert found["checks"] == {"servo": "passed", "servo-review": "passed"}
    assert (found["detail"], found["next"]) == MERGE
    assert found["other_checks"] == []
    assert line == f"{first} passed, {second} passed"


@pytest.mark.parametrize("first, second", [OLD, NEW])
def test_1_a_failed_one(ask, first, second):
    found, line = ask(run(first, "FAILURE"), status(second, "PENDING"))
    assert found["checks"] == {"servo": "failed", "servo-review": "pending"}
    assert found["other_checks"] == []
    assert line == f"{first} failed, {second} pending"


def test_4_names_that_only_look_like_them(ask):
    found, _ = ask(run(NEW[0]), status(NEW[1]), status(NEW[0], "FAILURE"), run(NEW[1], "FAILURE"))
    assert found["checks"] == {"servo": "passed", "servo-review": "passed"}
    assert sorted(x["name"] for x in found["other_checks"]) == sorted(NEW)


@pytest.mark.parametrize("turn", [1, -1])
def test_5_the_newest_of_both(ask, turn):
    checks = [run(OLD[0], "FAILURE", "12:10"), run(NEW[0], at="12:30"),
              status(OLD[1], "FAILURE", "12:11"), status(NEW[1], at="12:31")]
    found, line = ask(*checks[::turn])
    assert found["checks"] == {"servo": "passed", "servo-review": "passed"}
    assert found["other_checks"] == [] and line == f"{NEW[0]} passed, {NEW[1]} passed"


@pytest.mark.parametrize("checks, said", [
    ([run(NEW[0])], f"{NEW[0]} passed, {NEW[1]} not run"),
    ([status(NEW[1])], f"{NEW[0]} not run, {NEW[1]} passed"),
    ([run(OLD[0])], f"{OLD[0]} passed, {OLD[1]} not run"),
    ([run("lint")], f"{OLD[0]} not run, {OLD[1]} not run")])
def test_6_one_that_is_not_there(ask, checks, said):
    assert ask(*checks)[1] == said

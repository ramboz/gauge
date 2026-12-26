"""026-03: `gauge spend` says that hopper's cost isn't in it. All data is made up."""

import pytest

SEE = "See `gauge report` in its folder"
UNKNOWN = "1 without a known cost, for which hopper counts the cap of $1.50"


def line(amount, project="acme/shop"):
    return f"{project}: not counted here is what hopper's workers and reviews cost: {amount}. {SEE}"


def test_1_the_line_stands_in_the_warnings(shop):
    shop.log(*shop.built())
    shop.listed()
    assert shop.json("spend")["warnings"] == [line("$1.25")]
    done = shop.gauge("spend")
    assert done.returncode == 0
    assert done.stdout.endswith(f"## Warnings\n\n- {line('$1.25')}\n")
    assert shop.json("spend", "--by", "slice,model")["warnings"] == [line("$1.25")]


def test_1_after_the_warnings_of_today_and_in_the_order_of_the_list(shop, other):
    shop.log(*shop.built())
    other.log(*other.run(0.5))
    shop.listed(other, records=[shop.spent(1.5), shop.spent(-1)])
    dropped, *lines = shop.json("spend")["warnings"]
    assert "dropped 1 record" in dropped
    assert lines == [line("$1.25"), line("$0.50", "acme/bank")]


LOGS = {
    "a try and a review": (lambda s: s.built(), "$1.25"),
    "one cost isn't known": (
        lambda s: [*s.run(1.2), *s.run(None, minutes=20)], f"at least $1.20 ({UNKNOWN})"),
    "no cost is known": (lambda s: s.run(None), f"not known ({UNKNOWN})"),
    "a torn line": (lambda s: [*s.run(1.0), '{"time": "2026-03-'], "at least $1.00"),
    "a run that still goes on": (
        lambda s: [*s.run(1.0), s.running()],
        "at least $1.00 (1 still running, for which hopper counts the cap of $1.50)"),
    "an unknown kind without a cost": (lambda s: [*s.run(1.0), s.event("audit")], "$1.00"),
    "a worker that never started": (lambda s: [*s.run(1.0), *s.never_started()], "$1.00"),
    "an unknown kind with a cost": (
        lambda s: [*s.run(1.0), s.event("audit", cost=3)], "at least $1.00"),
    "a slice that another computer has": (
        lambda s: [*s.run(1.0), s.event("lost", minutes=20)], "at least $1.00"),
}


@pytest.mark.parametrize("name", LOGS)
def test_2_the_amount_is_the_one_of_gauge_report(shop, name):
    lines, amount = LOGS[name]
    shop.log(*lines(shop))
    shop.listed()
    shop.answers("search", "", "no network\n", 1)
    assert f"\nCost: {amount}\n" in shop.gauge("report").stdout
    assert shop.json("spend")["warnings"] == [line(amount)]


def test_3_since_counts_runs_from_that_day_on(shop):
    midnight = 12 * 60  # in minutes from the noon of 2026-03-01
    shop.log(*shop.run(1.0), *shop.run(0.5, minutes=midnight - 1),
             *shop.run(0.2, minutes=midnight), *shop.run(0.04, minutes=midnight + 60))
    shop.listed()
    for since, amount in (("2026-03-01", "$1.74"), ("2026-03-02", "$0.24")):
        assert shop.json("spend", "--since", since)["warnings"] == [line(amount)]
    assert shop.json("spend", "--since", "2026-03-03")["warnings"] == []
    shop.log(*shop.run(1.0), "torn")
    assert shop.json("spend", "--since", "2026-03-03")["warnings"] == [line("not known")]


def test_3_a_since_that_is_no_day_is_refused_by_cost_py(shop, tmp_path):
    shop.log(*shop.built())
    shop.listed()
    write_cost = 'import sys\nprint("--since takes YYYY-MM-DD", file=sys.stderr)\nsys.exit(2)\n'
    (tmp_path / "cost.py").write_text(write_cost)
    done = shop.gauge("spend", "--since", "yesterday")
    assert (done.returncode, done.stdout) == (2, "")
    assert "--records failed: --since takes YYYY-MM-DD" in done.stderr


def test_4_only_for_the_project_and_the_host_that_is_shown(shop, other):
    shop.log(*shop.built())
    other.log(*other.run(0.5))
    shop.listed(other)
    one, two = line("$1.25"), line("$0.50", "acme/bank")
    assert shop.json("spend", "--project", "acme/bank")["warnings"] == [two]
    assert shop.json("spend", "--host", "claude")["warnings"] == [one, two]
    for host in ("copilot", "codex"):
        assert shop.json("spend", "--host", host)["warnings"] == []


def test_5_a_log_that_cant_be_opened(shop):
    shop.log_is_a_folder()
    shop.listed()
    assert shop.json("spend")["warnings"] == [
        "acme/shop: hopper's log can't be opened: Is a directory. "
        "What its workers and reviews cost isn't counted here"]


def test_6_no_amount_changes(shop):
    shop.listed()
    before = shop.json("spend", "--by", "project,slice")
    shop.log(*shop.built())
    after = shop.json("spend", "--by", "project,slice")
    assert after["warnings"] and after["hosts"] == before["hosts"]
    assert after["hosts"]["claude"]["total"] == 1.5


def test_6_without_a_run_the_output_is_the_same_as_today(shop, tmp_path):
    shop.listed()
    today = shop.gauge("spend").stdout
    assert "Warnings" not in today
    for lines in ([], [shop.event("claim"), shop.event("waits", reason="no login")],
                  [shop.event("claim"), *shop.never_started()], [shop.event("audit")]):
        shop.log(*lines)
        assert shop.gauge("spend").stdout == today
    (tmp_path / "plain").mkdir()
    shop.list_folders([{"id": "acme/shop", "path": str(shop.path)},
                       {"id": "acme/plain", "path": str(tmp_path / "plain")},
                       {"id": "acme/gone", "path": str(tmp_path / "gone")}])
    assert shop.gauge("spend").stdout == today


def test_7_nothing_is_written_and_gh_isnt_called(shop):
    shop.log(*shop.built())
    shop.listed()
    before = shop.tree()
    assert shop.gauge("spend").returncode == 0
    assert shop.tree() == before and shop.calls() == []

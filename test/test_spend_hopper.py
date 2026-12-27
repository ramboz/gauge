"""026-03: `gauge spend` says that hopper's cost isn't in it. All data is made up."""

import json
from datetime import datetime, timedelta

import pytest
from conftest import git, write

from gauge import cli

LINE = ("acme/shop: not counted here is what hopper's workers and reviews cost: {}. "
        "See `gauge report` in its folder")
CAP = "for which hopper counts the cap of $1.50"


def event(what, day=1, **more):
    at = datetime(2026, 3, day, 12, 0).astimezone()
    return {"time": at.isoformat(), "slice": "001-01", "what": what, **more}


def a_run(cost, day=1, name="a", **more):
    key = {"run": f"{name}-{day}", "cap": 1.5, "job": "worker"}
    return [event("start", day, **key), event("end", day, cost=cost, **key, **more)]


@pytest.fixture
def shop(tmp_path, monkeypatch, capsys):
    """Returns a call: write these lines as hopper's log, and give the warnings of `spend`."""
    folder = tmp_path / "shop"
    folder.mkdir()
    git(folder, "init", "-q")
    config = {"version": 1, "projects": [{"id": "acme/shop", "path": str(folder)}]}
    monkeypatch.setenv("GAUGE_CONFIG", str(write(tmp_path, "c.json", json.dumps(config))))
    monkeypatch.setenv("GAUGE_COST_PY", str(write(tmp_path, "cost.py", "")))

    def warnings(lines, *args):
        if lines is not None:
            text = "".join((x if isinstance(x, str) else json.dumps(x)) + "\n" for x in lines)
            write(folder, ".git/hopper/log.jsonl", text)
        assert cli.main(["spend", "--json", *args]) == 0
        return json.loads(capsys.readouterr().out)["warnings"]

    warnings.folder = folder
    return warnings


@pytest.mark.parametrize("lines, amount", [
    ([*a_run(1.0), *a_run(0.25, name="b")], "$1.25"),
    (a_run(None), f"not known (1 without a known cost, {CAP})"),
    ([*a_run(1.0), "{torn"], "at least $1.00"),
    ([*a_run(1.0), event("audit")], "$1.00"),
    ([*a_run(1.0), event("audit", cost=2)], "at least $1.00"),
    ([*a_run(1.0), event("lost")], "at least $1.00"),
])
def test_the_amount(shop, lines, amount):
    assert shop(lines) == [LINE.format(amount)]


@pytest.mark.parametrize("lines", [None, [], [event("claim")], a_run(0, void=True),
                                   [event("claim"), event("lost")]])
def test_no_run_no_line(shop, lines):
    assert shop(lines) == []


def test_since_project_and_host(shop):
    lines = [*a_run(1.0), *a_run(0.5, day=2)]
    assert shop(lines, "--since", "2026-03-02") == [LINE.format("$0.50")]
    assert shop(lines, "--since", "2026-03-03") == []
    assert shop([*lines, "{torn"], "--since", "2026-03-03") == [LINE.format("not known")]
    assert shop([*a_run(0, void=True), "{torn"]) == [LINE.format("not known")]
    assert shop(lines, "--host", "claude") == [LINE.format("$1.50")]
    assert shop(lines, "--host", "codex") == []
    assert len(shop(lines, "--project", "other/repo")) == 1  # only "not in the registry"


def test_a_since_that_only_cost_py_can_read_gives_no_amount(shop):
    since = (datetime(2026, 3, 1) + timedelta(days=1)).strftime("%Y%m%d")
    assert shop(a_run(1.0), "--since", since) == [LINE.format("not known")]


def test_a_log_that_cant_be_opened(shop):
    (shop.folder / ".git/hopper/log.jsonl").mkdir(parents=True)
    assert shop(None) == ["acme/shop: hopper's log can't be opened: Is a directory. "
                          "What its workers and reviews cost isn't counted here"]

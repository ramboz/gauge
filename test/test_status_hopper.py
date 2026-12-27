"""026-04: `gauge status` and the statusline say that hopper's cost isn't in them. All data
is made up."""

import io
import json

import pytest
from conftest import git, write
from test_spend_hopper import LINE, a_run, event

from gauge import cli

GO_ON = ("Nothing open in the release plans. What hopper built, what waits for you and what is "
         "stuck: `gauge report`, in the project's folder.")
SHOP = LINE.format("$1.00")
SPEC = "---\nstatus: ready\nrelease: checkout\n---\n# Spec 001\n"
SLICE = "---\nstatus: ready\n---\n# 001-01\n"
TODAY = "2026-03-10"


@pytest.fixture
def shop(tmp_path, monkeypatch, capsys):
    folder = tmp_path / "shop"
    folder.mkdir()
    git(folder, "init", "-q")
    git(folder, "commit", "-q", "--allow-empty", "-m", "x",
        date="2026-03-01T12:00:00+00:00")
    config = {"version": 1, "projects": [{"id": "acme/shop", "path": str(folder)}]}
    monkeypatch.setenv("GAUGE_CONFIG", str(write(tmp_path, "c.json", json.dumps(config))))
    monkeypatch.setenv("GAUGE_COST_PY", str(write(tmp_path, "cost.py", "")))

    class Shop:
        def log(self, lines):
            text = "".join(json.dumps(x) + "\n" for x in lines)
            write(folder, ".git/hopper/log.jsonl", text)

        def no_log_but_a_folder(self):
            (folder / ".git/hopper/log.jsonl").mkdir(parents=True)

        def a_release(self):
            write(folder, "docs/specs/001-pay/spec.md", SPEC)
            write(folder, "docs/specs/001-pay/slice-01-card.md", SLICE)

        def status(self, *args):
            assert cli.main(["status", "--today", TODAY, *args]) == 0
            out = capsys.readouterr().out
            return json.loads(out) if "--json" in args else out

        def line(self):
            payload = json.dumps({"cwd": str(folder)})
            monkeypatch.setattr("sys.stdin", io.StringIO(payload))
            assert cli.main(["statusline", "--live", "--today", TODAY]) == 0
            return capsys.readouterr().out

    return Shop()


def attention(text):
    return text.split("## Attention\n\n")[1].split("\n\n")[0].rstrip("\n")


def test_status_warns_and_points_to_the_report(shop):
    shop.log(a_run(1.0))
    got = shop.status("--json")
    assert got["warnings"][-1] == SHOP and got["attention"] == []
    text = shop.status()
    assert f"- {SHOP}\n" in text and attention(text) == GO_ON


def test_a_log_that_cant_be_opened(shop):
    shop.no_log_but_a_folder()
    assert attention(shop.status()) == GO_ON
    assert shop.line().endswith(" · without hopper\n")


def test_without_a_run_nothing_is_added(shop):
    shop.log([event("claim")])
    assert attention(shop.status()) == "Nothing open."
    assert "hopper" not in shop.line()


def test_a_list_with_something_in_it_stays(shop):
    shop.a_release()
    before = attention(shop.status())
    shop.log(a_run(1.0))
    assert attention(shop.status()) == before != GO_ON


@pytest.mark.parametrize("release", [False, True])
def test_the_statusline(shop, release):
    if release:
        shop.a_release()
    before = shop.line()
    shop.log(a_run(1.0))
    assert shop.line() == before.rstrip("\n") + " · without hopper\n"

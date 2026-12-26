"""026-01: plain words for `--since` and for a missing log. All data is made up."""

from datetime import datetime
from pathlib import Path

import pytest

NO_LOG = ("there is no log of hopper in this clone (hopper keeps it in the clone where it "
          "runs)")
NO_LOGIN = "To get started with GitHub CLI, please run:  gh auth login"


@pytest.mark.parametrize("when", ["2026-03-01", "2026-03-01T00:00", "2026-03-01T18:30"])
def test_1_a_day_and_a_minute_work_as_today(shop, when):
    shop.log(*shop.built())
    since = datetime.fromisoformat(shop.json("report", "--since", when)["since"])
    assert since == datetime.fromisoformat(when).astimezone()


@pytest.mark.parametrize("when", [
    "yesterday", "", "2026-13-01", "2026-02-30", "2026-3-1", "20260301", "2026-W10-1",
    "2026-03-01T18", "2026-03-01T24:00", "2026-03-01T18:60", "2026-03-01T18:30:00",
    "2026-03-01T18:30Z", "2026-03-01 18:30", " 2026-03-01", "2026-03-01 ",
    "\u0662\u0660\u0662\u0666-03-01",
])
def test_2_any_other_value_is_refused_in_plain_words(shop, when):
    shop.log(*shop.built())
    done = shop.gauge("report", f"--since={when}")
    assert (done.returncode, done.stdout) == (2, "")
    assert done.stderr.splitlines()[-1] == (
        "gauge report: error: argument --since: must be YYYY-MM-DD or YYYY-MM-DDTHH:MM, "
        f"in local time, not '{when}'")


def test_2_a_day_far_away_works_or_is_refused_in_plain_words(shop):
    shop.log(*shop.built())
    done = shop.gauge("report", "--since", "0001-01-01")
    assert done.returncode in (0, 2) and "Traceback" not in done.stderr
    if done.returncode:
        assert done.stderr.splitlines()[-1].endswith("in local time, not '0001-01-01'")


def test_3_without_a_log_but_with_github(shop):
    shop.answers("search", [shop.pull(8, "002-01")])
    done = shop.gauge("report")
    assert done.returncode == 0 and "002-01" in done.stdout
    assert f"  - {NO_LOG}, so tries and costs aren't known" in done.stdout.splitlines()
    assert f"{NO_LOG}, so tries and costs aren't known" in shop.json("report")["not_known"]


def test_4_without_a_log_and_without_github(shop):
    shop.answers("search", "", f"{NO_LOGIN}\nMore words\n", 4)
    done = shop.gauge("report")
    assert (done.returncode, done.stdout) == (2, "")
    assert done.stderr == f"gauge: {NO_LOG}, and GitHub doesn't answer: {NO_LOGIN}\n"


def test_5_a_slice_that_the_log_doesnt_have(shop):
    shop.log(*shop.built())
    shop.answers("search", [shop.pull(7, "001-01"), shop.pull(8, "002-01")])
    line = "002-01: not in this clone's log, so its tries and cost aren't known"
    assert f"  - {line}" in shop.gauge("report").stdout.splitlines()
    assert shop.json("report")["not_known"] == [line]


def test_6_a_log_that_cant_be_opened_reads_as_today(shop):
    shop.log_is_a_folder()
    line = "hopper's log can't be opened: Is a directory"
    assert f"{line}, so tries and costs aren't known" in shop.gauge("report").stdout
    shop.answers("search", "", "no network\n", 1)
    done = shop.gauge("report")
    assert (done.returncode, done.stdout) == (2, "")
    assert done.stderr == f"gauge: {line}, and GitHub doesn't answer: no network\n"


def test_7_the_readme_says_where_the_log_is():
    text = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
    limits = text.split("\n## Honest limits\n")[1].split("\n## ")[0]
    assert "- **hopper's log is in the clone it ran in.**" in limits
    assert "hopper's log on this computer" not in " ".join(text.split())

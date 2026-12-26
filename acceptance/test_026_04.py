"""026-04: `gauge status` and the statusline say that hopper's cost isn't in them. All made up."""

import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
NOT_COUNTED = ("{}: not counted here is what hopper's workers and reviews cost: {}. "
               "See `gauge report` in its folder")
SHOP = NOT_COUNTED.format("acme/shop", "$1.25")
GO_ON = ("Nothing open in the release plans. What hopper built, what waits for you and what is "
         "stuck: `gauge report`, in the project's folder.")
DAY = ("--today", "2026-03-10")


def commit(project, when="2026-03-01T12:00:00+00:00"):
    project.git("add", "-A")
    project.git("commit", "-q", "--allow-empty", "-m", "x", date=when)


def with_a_release(project):
    """The specs and the release plan of the fixture, committed."""
    shutil.copytree(ROOT / "test/fixtures/pegboard/repo/docs", project.path / "docs")
    commit(project)


def attention(text):
    return text.split("## Attention\n\n")[1].split("\n\n")[0].rstrip("\n")


def statusline(project):
    payload = {"cwd": str(project.path), "workspace": {"project_dir": str(project.path)}}
    done = project.gauge("statusline", "--live", *DAY, stdin=json.dumps(payload))
    assert (done.returncode, done.stderr) == (0, "")
    return done.stdout


def test_1_status_has_the_line_of_spend(shop, other):
    for project in (shop, other):
        commit(project)
    shop.log(*shop.built())
    other.log(*other.run(None))
    shop.listed(other)
    bank = NOT_COUNTED.format("acme/bank", "not known (1 without a known cost, for which hopper "
                              "counts the cap of $1.50)")
    assert shop.json("status", *DAY)["warnings"] == [SHOP, bank]
    assert shop.json("spend")["warnings"] == [SHOP, bank]
    assert shop.json("status", *DAY, "--project", "acme/bank")["warnings"] == [bank]
    assert f"\n- {SHOP}\n" in shop.gauge("status", *DAY).stdout


def test_1_the_lines_come_after_the_warnings_of_today(shop, other):
    for project in (shop, other):
        commit(project)
        project.log(*project.built())
    (other.path / ".hopper").mkdir()
    (other.path / ".hopper/passes.jsonl").write_text("torn\n")
    shop.listed(other, records=[shop.spent(1.5), shop.spent(-1)])
    *before, one, two = shop.json("status", *DAY)["warnings"]
    assert [one, two] == [SHOP, NOT_COUNTED.format("acme/bank", "$1.25")]
    assert "dropped 1 record" in before[0] and "hopper: passes.jsonl" in before[-1]


def test_1_also_if_the_spending_cant_be_read(shop, tmp_path):
    commit(shop)
    shop.log(*shop.built())
    shop.listed()
    (tmp_path / "cost.py").unlink()
    *_, spending, last = shop.json("status", *DAY)["warnings"]
    assert "spend shown as unknown" in spending and last == SHOP


def test_2_an_empty_attention_list_points_to_the_report(shop, other):
    for project in (shop, other):
        commit(project)
    shop.log(*shop.built())
    shop.listed(other)
    done = shop.gauge("status", *DAY)
    assert attention(done.stdout) == GO_ON and "Nothing open." not in done.stdout
    assert shop.json("status", *DAY)["attention"] == []
    alone = shop.gauge("status", *DAY, "--project", "acme/bank").stdout
    assert attention(alone) == "Nothing open."


def test_2_also_if_the_log_cant_be_opened(shop):
    commit(shop)
    shop.log_is_a_folder()
    shop.listed()
    assert attention(shop.gauge("status", *DAY).stdout) == GO_ON


def test_2_a_list_with_something_in_it_stays(shop):
    with_a_release(shop)
    shop.listed()
    before = attention(shop.gauge("status", *DAY).stdout)
    assert "checkout-v2" in before
    shop.log(*shop.built())
    done = shop.gauge("status", *DAY).stdout
    assert attention(done) == before and GO_ON not in done and SHOP in done


@pytest.mark.parametrize("since, records, line", [
    ("2026-03-01", None, "gauge · acme/shop · claude $1.50 · without hopper\n"),
    ("2025-01-01", None, "gauge · acme/shop · claude $1.50 · without hopper · 90d\n"),
    ("2026-03-01", [], "gauge · acme/shop · no spend · without hopper\n"),
])
def test_3_the_statusline_of_a_project(shop, since, records, line):
    commit(shop, f"{since}T12:00:00+00:00")
    shop.log(*shop.built())
    shop.listed(records=records)
    assert statusline(shop) == line


def test_3_the_statusline_of_a_release(shop):
    with_a_release(shop)
    shop.log(*shop.built())
    shop.listed(records=[shop.spent(1.5, spec="007", slice="007-02", item_source="tag")])
    assert statusline(shop) == (
        "gauge · checkout-v2 1/2 · ⚪ unknown · claude $1.50 · without hopper\n")


def test_3_also_if_all_runs_are_older_than_its_90_days(shop):
    commit(shop)
    shop.log(*shop.run(1.0, minutes=-200 * 24 * 60))
    shop.listed()
    assert statusline(shop) == "gauge · acme/shop · claude $1.50 · without hopper\n"


def test_3_also_if_the_log_cant_be_opened(shop):
    commit(shop)
    shop.log_is_a_folder()
    shop.listed()
    assert statusline(shop) == "gauge · acme/shop · claude $1.50 · without hopper\n"
    assert any("can't be opened" in w for w in shop.json("status", *DAY)["warnings"])


def test_4_without_a_run_all_is_as_today(shop):
    commit(shop)
    shop.listed()
    today = shop.gauge("status", *DAY).stdout
    assert attention(today) == "Nothing open." and "hopper" not in today
    assert statusline(shop) == "gauge · acme/shop · claude $1.50\n"
    for lines in ([], [shop.event("claim"), shop.event("waits", reason="no login")],
                  [shop.event("claim"), *shop.never_started()]):
        shop.log(*lines)
        assert shop.gauge("status", *DAY).stdout == today
        assert statusline(shop) == "gauge · acme/shop · claude $1.50\n"


def test_4_a_warning_about_hopper_v0_isnt_such_a_line(shop):
    commit(shop)
    (shop.path / ".hopper").mkdir()
    (shop.path / ".hopper/passes.jsonl").write_text("torn\n")
    shop.listed()
    text = shop.gauge("status", *DAY).stdout
    assert "hopper: passes.jsonl" in text and attention(text) == "Nothing open."
    assert statusline(shop) == "gauge · acme/shop · claude $1.50\n"


def test_5_only_the_warnings_change_in_the_data(shop):
    with_a_release(shop)
    shop.listed()
    before = shop.json("status", *DAY)
    shop.log(*shop.built())
    after = shop.json("status", *DAY)
    assert after.pop("warnings") == [*before.pop("warnings"), SHOP]
    assert after == before


def test_6_the_readme_names_the_words():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    section = text.split("\n## Claude Code statusline\n")[1].split("\n## ")[0]
    assert "· without hopper" in section

"""026-02: a repository that `gh` can't see isn't reported as empty. All data is made up."""

import pytest

SECOND = "pr list -R acme/shop --state all --limit 1 --json number"
UNSEEN = "GraphQL: Could not resolve to a Repository with the name 'acme/shop'. (repository)"


@pytest.fixture
def unseen(shop):
    """What `gh` does for a repository that the login can't see."""
    shop.answers("search", [])
    shop.answers("plain", "", f"{UNSEEN}\nMore words\n", 1)
    return shop


def test_1_an_empty_list_is_asked_again_without_the_search(shop):
    shop.log(*shop.built())
    assert shop.gauge("report").returncode == 0
    first, second = shop.calls()
    assert first.startswith("pr list ") and "--search head:hopper/" in first
    assert second == SECOND


@pytest.mark.parametrize("remote", ["https://git.example.com/acme/shop.git", None])
def test_1_without_a_remote_on_github_it_names_no_repository(shop, remote):
    shop.git("remote", "remove", "origin")
    if remote:
        shop.git("remote", "add", "origin", remote)
    shop.log(*shop.built())
    assert shop.gauge("report").returncode == 0
    assert shop.calls()[1] == SECOND.replace("-R acme/shop ", "")


def test_2_with_a_log_the_report_is_made_from_it(unseen):
    unseen.log(*unseen.built())
    data = unseen.json("report")
    assert data["github"] is False
    assert [(s["slice"], s["state"], s["state_from"]) for s in data["slices"]] == [
        ("001-01", "waiting", "log")]
    assert data["not_known"] == [f"GitHub: {UNSEEN}",
                                 "what was merged or closed since hopper ended"]
    done = unseen.gauge("report")
    assert done.returncode == 0 and "(by the log alone)" in done.stdout
    assert f"  - GitHub: {UNSEEN}\n" in done.stdout
    assert "doesn't show its pull request" not in done.stdout


def test_3_without_a_log_it_exits_2_with_the_reason(unseen):
    done = unseen.gauge("report")
    assert (done.returncode, done.stdout) == (2, "")
    assert f"GitHub doesn't answer: {UNSEEN}\n" in done.stderr
    assert "More words" not in done.stderr


@pytest.mark.parametrize("plain", ["[]", '[{"number": 3}]', "", "<html>"])
def test_4_if_the_repository_is_seen_all_is_as_today(shop, plain):
    shop.answers("plain", plain, "a warning\n")
    done = shop.gauge("report")
    assert done.returncode == 0 and "Nothing from hopper." in done.stdout
    data = shop.json("report")
    assert data["github"] is True and not any("GitHub" in x for x in data["not_known"])
    shop.log(*shop.built())
    assert shop.json("report")["not_known"] == ["001-01: GitHub doesn't show its pull request"]


@pytest.mark.parametrize("answer", ["failed", "unreadable", "a pull request", "from a fork"])
def test_5_no_second_call_for_any_other_answer(shop, answer):
    shop.log(*shop.built())
    shop.answers("search", *{
        "failed": ("", "no network\n", 1),
        "unreadable": ("<html>",),
        "a pull request": ([shop.pull(7, "001-01")],),
        "from a fork": ([shop.pull(7, "001-01", isCrossRepository=True)],),
    }[answer])
    assert shop.gauge("report").returncode == 0
    assert len(shop.calls()) == 1


def test_6_the_second_call_cant_ask_the_person(shop):
    shop.log(*shop.built())
    assert shop.gauge("report", stdin="yes\n").returncode == 0
    assert shop.calls("asked") == ["prompt=1 stdin="] * 2

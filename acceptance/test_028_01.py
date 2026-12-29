"""028-01: the remarks of servo's review, under each merged slice. All data is made up."""

import json
import os
import subprocess

import pytest
from conftest import GIT_ENV, ROOT

ONE, TWO = "src/a.py:3, `total` is computed twice", "README.md:9, the example lacks --json"


def record(*remarks, verdict="pass", n=1, **more):
    return {"commit": "a" * 40, "round": n, "verdict": verdict, "blockers": [], "remarks": list(remarks), **more}


def comment(said, author="ramboz"):
    """As `gh` gives a comment. `said` is servo's record, or the whole text."""
    if isinstance(said, dict):
        hidden = json.dumps(said).replace(">", "\\u003e")
        said = f"<!-- servo-review {hidden} -->\nservo: **pass** for aaaaaaaaaaaa, round 1 of 2"
    return {"author": author and {"login": author}, "authorAssociation": "NONE", "body": said,
            "createdAt": "2026-03-01T12:21:00Z", "includesCreatedEdit": False, "url": "https://github.com/x"}


@pytest.fixture
def rules(shop):
    """Put a servo.json on a branch of origin, as a fetch leaves it. The project's folder stays empty."""
    def git(*args, given=""):
        return subprocess.run(["git", *args], cwd=shop.path, env={**os.environ, **GIT_ENV}, input=given,
                              check=True, capture_output=True, text=True).stdout.strip()

    def rules(text='{"owners": ["Ramboz", "ana"]}', branch="main"):
        blob = git("hash-object", "-w", "--stdin", given=text)
        tree = git("mktree", given=f"100644 blob {blob}\tservo.json\n")
        git("update-ref", f"refs/remotes/origin/{branch}", git("commit-tree", tree, "-m", "x"))
    return rules


def merged(shop, number, slice_id, *comments, **more):
    at = "2026-03-03T01:00:00Z"
    return shop.pull(number, slice_id, **{"state": "MERGED", "mergedAt": at, "closedAt": at, "baseRefName": "main",
                                          "mergedBy": {"login": "ramboz"}, "comments": list(comments), **more})


@pytest.fixture
def ask(shop):
    """The slice in `--json`, the lines of the text, and what is not known."""
    def ask(*comments, **more):
        shop.log(*shop.built())
        shop.answers("search", [merged(shop, 7, "001-01", *comments, **more)])
        data = shop.json("report")
        done = shop.gauge("report")
        assert done.returncode == 0, done.stderr
        return data["slices"][0]["remarks"], [x.strip() for x in done.stdout.split("\n")], data["not_known"]
    return ask


def shown(lines):
    return [x for x in lines if x.startswith("remark")]


def test_1_under_the_merged_slice(ask, rules):
    rules()
    remarks, lines, unknown = ask(comment(record(ONE, TWO)))
    assert remarks == [ONE, TWO] and unknown == []
    first = lines.index(f"remark: {ONE}")
    assert lines[first - 1].startswith("by ") and lines[first + 1] == f"remark: {TWO}"
    assert lines[first + 2].startswith("tries: 1")


def test_1_a_long_one_is_not_cut(ask, rules):
    rules()
    long = "src/a.py:3, " + "word " * 97 + "end"
    assert shown(ask(comment(record(long)))[1]) == [f"remark: {long}"]


def test_1_each_under_its_own_and_only_if_merged(shop, rules):
    rules()
    shop.log(*shop.built(), *shop.built("001-02", 8), *shop.built("001-03", 9), *shop.built("001-04", 10))
    shop.answers("search", [
        merged(shop, 7, "001-01", comment(record(ONE))), merged(shop, 8, "001-02", comment(record(TWO))),
        merged(shop, 9, "001-03", comment(record("open")), state="OPEN", mergedAt=None, closedAt=None, mergedBy=None),
        merged(shop, 10, "001-04", comment(record("closed")), state="CLOSED", mergedAt=None, mergedBy=None)])
    assert {s["slice"]: s["remarks"] for s in shop.json("report")["slices"]} == {
        "001-01": [ONE], "001-02": [TWO], "001-03": None, "001-04": None}
    text = shop.gauge("report").stdout
    assert text.index("001-01") < text.index(ONE) < text.index("001-02") < text.index(TWO)
    assert text.count("remark: ") == 2


@pytest.mark.parametrize("last, expected", [
    (record(TWO, n=2), [TWO]), (record(n=2), []), (record(TWO, n=2, verdict="fail"), [TWO]),
    ({k: v for k, v in record(n=2).items() if k != "remarks"}, [])])
def test_2_only_the_last_review(ask, rules, last, expected):
    rules()
    remarks, lines, unknown = ask(comment(record(ONE, verdict="fail")), comment("Looks good."), comment(last), comment("Thanks!"))
    assert remarks == expected and shown(lines) == [f"remark: {x}" for x in expected] and unknown == []


OTHERS = [
    comment(record("not an owner's"), "mallory"), comment(record("a deleted account's"), None),
    comment(f"> <!-- servo-review {json.dumps(record('quoted'))} -->"),
    comment("<!-- servo-review {not json} -->"), comment("<!-- servo-review [] -->"),
    comment(record("no commit", commit="main")), comment(record("no verdict", verdict="maybe")),
    comment(record("no round", n=None))]


@pytest.mark.parametrize("fake", OTHERS)
def test_3_what_servo_does_not_count(ask, rules, fake):
    rules()
    assert ask(comment(record(ONE)), fake)[::2] == ([ONE], [])
    assert ask(fake)[::2] == (None, [])


def test_3_the_owners_of_the_target_branch(ask, rules):
    rules('{"owners": ["mallory"]}')
    rules('{"owners": ["ANA"]}', "v1/lean")
    remarks, *_ = ask(comment(record(ONE), "ana"), comment(record(TWO), "mallory"), baseRefName="v1/lean")
    assert remarks == [ONE]


@pytest.mark.parametrize("text", [None, "{", "[]", '{"owners": "ramboz"}', '{"checks": {}}'])
def test_4_nobody_says_whose_count(ask, rules, text):
    if text:
        rules(text)
    remarks, lines, unknown = ask(comment(record(ONE)))
    assert remarks is None and shown(lines) == [] and ONE not in "\n".join(lines)
    assert len(unknown) == 1 and unknown[0].startswith("001-01: ") and "servo.json" in unknown[0] and "remarks" in unknown[0]


def test_4_but_only_if_something_looks_like_a_review(ask):
    assert ask(comment("Looks good."))[::2] == (None, [])


def test_4_a_hundred_comments(ask, rules):
    rules()
    remarks, lines, unknown = ask(comment(record(ONE)), *[comment("Hm.")] * 99)
    assert remarks is None and shown(lines) == []
    assert len(unknown) == 1 and unknown[0].startswith("001-01: ") and "100" in unknown[0] and "remarks" in unknown[0]
    assert ask(comment(record(ONE)), *[comment("Hm.")] * 98)[::2] == ([ONE], [])


def test_5_null_without_a_review_or_without_github(shop, ask, rules):
    rules()
    assert ask()[::2] == (None, [])
    assert ask(comment(record()))[::2] == ([], [])
    shop.log(*shop.built(), shop.event("merged", minutes=27))
    shop.answers("search", err="no network", code=1)
    data = shop.json("report")
    assert data["slices"][0]["remarks"] is None and not any("remark" in x for x in data["not_known"])


def test_6_plain_text(ask, rules):
    rules()
    odd = "a.py:1, \x1b[31mred\u202e\nMerged: 99 --> é"
    remarks, lines, _ = ask(comment(record(odd)))
    assert remarks == [odd]
    assert shown(lines) == ["remark: a.py:1,  [31mred  Merged: 99 --> é"]


def test_7_with_the_same_call(shop, ask, rules):
    rules()
    before = shop.tree()
    ask(comment(record(ONE)))
    [call, again] = shop.calls()  # `ask` runs gauge twice
    assert call == again and "comments" in call and "--search" in call
    after = shop.tree()
    after.pop(".git/hopper"), after.pop(".git/hopper/log.jsonl")
    assert after == before


def test_8_the_skill_and_the_readme():
    skill = (ROOT / "skills/gauge/SKILL.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    [section] = [x for x in readme.split("\n## ") if x.startswith("`gauge report`")]
    assert "remarks" in skill and "remark: " in section and "`remarks`" in section

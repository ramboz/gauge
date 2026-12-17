"""Slice 018-01: the project registry."""

import json

import pytest
from conftest import run_gauge

from gauge.registry import RegistryError, load, project_for


def write(tmp_path, data, name="config.json"):
    p = tmp_path / name
    p.write_text(json.dumps(data) if not isinstance(data, str) else data)
    return p


GOOD = {"version": 1, "projects": [
    {"id": "acme/shop", "path": "/w/shop", "deadline": "2027-01-31"},
    {"id": "acme/api", "path": "/w/api", "appetiteWindow": "unknown"},
]}


def test_reads_gauge_config_first(tmp_path, monkeypatch):
    p = write(tmp_path, GOOD)
    monkeypatch.setenv("GAUGE_CONFIG", str(p))
    monkeypatch.setenv("HOME", str(tmp_path / "nohome"))
    reg = load()
    assert [x["id"] for x in reg] == ["acme/shop", "acme/api"]
    assert reg[0]["deadline"] == "2027-01-31" and reg[0]["appetiteWindow"] is None
    assert reg[1]["appetiteWindow"] == "unknown" and reg[1]["deadline"] is None


def test_falls_back_to_home_config_and_expands_tilde(tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / ".config/gauge").mkdir(parents=True)
    write(home / ".config/gauge", {"version": 1, "projects": [
        {"id": "acme/shop", "path": "~/code/shop"}]})
    monkeypatch.delenv("GAUGE_CONFIG", raising=False)
    monkeypatch.setenv("HOME", str(home))
    reg = load()
    assert reg[0]["path"] == str(home / "code/shop")


def test_missing_registry_names_both_locations_and_an_example(tmp_path, monkeypatch):
    monkeypatch.setenv("GAUGE_CONFIG", str(tmp_path / "absent.json"))
    with pytest.raises(RegistryError) as err:
        load()
    msg = str(err.value)
    assert "GAUGE_CONFIG" in msg and "~/.config/gauge/config.json" in msg
    assert '"projects"' in msg and '"version": 1' in msg


def test_cli_exits_2_on_a_missing_registry_without_a_traceback(tmp_path):
    out = run_gauge("status", env={"GAUGE_CONFIG": str(tmp_path / "absent.json")})
    assert out.returncode == 2
    assert "~/.config/gauge/config.json" in out.stderr
    assert "Traceback" not in out.stderr


BAD = [
    ({"version": 1, "projects": [{"id": "shop", "path": "/w/shop"}]}, "shop"),
    ({"version": 1, "projects": [{"id": "a/b", "path": "/w/x"}, {"id": "a/b", "path": "/w/y"}]},
     "a/b"),
    ({"version": 1, "projects": [{"id": "a/b", "path": "/w/x"}, {"id": "a/c", "path": "/w/x"}]},
     "a/c"),
    ({"version": 1, "projects": [{"id": "a/b", "path": "/w/x", "deadline": "31/01/2027"}]},
     "a/b"),
    ({"version": 1, "projects": [{"id": "a/b", "path": "/w/x", "appetiteWindow": "soon"}]},
     "a/b"),
    ({"version": 1, "projects": [{"id": "a/b", "path": "/w/x", "deadline": "2027-02-30"}]},
     "a/b"),
    ({"version": 2, "projects": []}, "version"),
    ({"version": 1, "projects": [{"id": "a/b"}]}, "a/b"),
    ("{not json", "config.json"),
]


@pytest.mark.parametrize("data,named", BAD)
def test_bad_entries_are_rejected_naming_them(tmp_path, monkeypatch, data, named):
    monkeypatch.setenv("GAUGE_CONFIG", str(write(tmp_path, data)))
    with pytest.raises(RegistryError) as err:
        load()
    assert named in str(err.value)


def test_project_for_longest_containing_folder(tmp_path):
    reg = [{"id": "a/outer", "path": str(tmp_path / "w")},
           {"id": "a/inner", "path": str(tmp_path / "w/inner")}]
    assert project_for(reg, str(tmp_path / "w/inner/src"))["id"] == "a/inner"
    assert project_for(reg, str(tmp_path / "w/other"))["id"] == "a/outer"
    assert project_for(reg, str(tmp_path / "w"))["id"] == "a/outer"
    assert project_for(reg, str(tmp_path / "w/.claude/worktrees/x"))["id"] == "a/outer"
    assert project_for(reg, str(tmp_path / "wx")) is None
    assert project_for(reg, str(tmp_path)) is None
    assert project_for(reg, None) is None


def test_registry_is_never_written(tmp_path, monkeypatch):
    p = write(tmp_path, GOOD)
    before = p.read_bytes()
    monkeypatch.setenv("GAUGE_CONFIG", str(p))
    load()
    run_gauge("status", env={"GAUGE_CONFIG": str(p)})
    assert p.read_bytes() == before


def test_gauge_config_wins_over_the_home_file(tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / ".config/gauge").mkdir(parents=True)
    write(home / ".config/gauge", {"version": 1, "projects": [{"id": "h/h", "path": "/h"}]})
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("GAUGE_CONFIG", str(write(tmp_path, GOOD)))
    assert load()[0]["id"] == "acme/shop"


def test_non_object_entry_and_relative_path_are_named(tmp_path, monkeypatch):
    monkeypatch.setenv("GAUGE_CONFIG", str(write(tmp_path, {"version": 1, "projects": ["x"]})))
    with pytest.raises(RegistryError, match=r"entry 1"):
        load()
    monkeypatch.setenv("GAUGE_CONFIG", str(write(tmp_path, {"version": 1, "projects": [
        {"id": "a/b", "path": "code/b"}]})))
    with pytest.raises(RegistryError, match=r"a/b.*absolute"):
        load()

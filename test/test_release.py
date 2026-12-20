"""Slice 021-02: release with release-please and per-host zips."""

import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ZIP = ROOT / "scripts" / "build_release_zip.py"
HOSTS = ("claude", "codex", "copilot")
GITHUB = ROOT / ".github"


def run(*args, cwd=None):
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    return subprocess.run([sys.executable, str(ZIP), *map(str, args)], env=env, cwd=cwd,
                          capture_output=True, text=True, timeout=60)


def version():
    return json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["version"]


def committed_plugin_jsons():
    names = {".claude-plugin/plugin.json", ".codex-plugin/plugin.json"}
    names |= {p.relative_to(ROOT).as_posix() for p in (ROOT / "hosts").rglob("plugin.json")}
    return names


# AC 1: release-please config: simple, v-tag without component, servo's changelog
# sections, and extra-files bumping every committed plugin.json.
def test_release_please_config():
    config = json.loads((GITHUB / "release-please-config.json").read_text())
    assert config["release-type"] == "simple"
    assert config["include-v-in-tag"] is True
    assert config["include-component-in-tag"] is False
    package = config["packages"]["."]
    bumped = {f["path"] for f in package["extra-files"]
              if f.get("type") == "json" and f.get("jsonpath") == "$.version"}
    assert bumped == committed_plugin_jsons()
    sections = [(s["type"], s["section"], s.get("hidden", False))
                for s in package["changelog-sections"]]
    assert sections == [
        ("feat", "Features", False), ("fix", "Bug Fixes", False),
        ("perf", "Performance", False), ("docs", "Documentation", False),
        ("chore", "Miscellaneous", True), ("refactor", "Refactoring", True),
        ("test", "Tests", True), ("ci", "CI", True), ("build", "Build", True)]


# AC 2: the first release is v1.0.0-beta.1, published as a GitHub pre-release (owner,
# 2026-12-17). `release-as` pinned it; once it is out, `release-as` must go, or every
# later release PR proposes it again. Prerelease versioning keeps later ones on beta.N
# until the owner says otherwise.
def test_first_release_is_1_0_0_beta_1_as_a_prerelease():
    config = json.loads((GITHUB / "release-please-config.json").read_text())
    package = config["packages"]["."]
    current = json.loads((GITHUB / ".release-please-manifest.json").read_text())["."]
    if current == "0.0.0":  # before the first release
        assert package["release-as"] == "1.0.0-beta.1"
    else:
        assert "release-as" not in package, "drop release-as after the first release"
    assert package["prerelease"] is True
    assert (package["versioning"], package["prerelease-type"]) == ("prerelease", "beta")
    for rel in committed_plugin_jsons():
        assert json.loads((ROOT / rel).read_text())["version"] == current, rel
    toml = (ROOT / "pyproject.toml").read_text()
    assert re.search(rf'^version = "{re.escape(current)}"$', toml, re.M)
    bumped = {f["path"] for f in package["extra-files"]}
    assert "pyproject.toml" in bumped
    # gauge --version and every packaged copy of it move with the release
    inits = {"gauge/__init__.py"} | {p.relative_to(ROOT).as_posix()
                                     for p in (ROOT / "hosts").rglob("gauge/__init__.py")}
    generic = {f["path"] for f in package["extra-files"] if f.get("type") == "generic"}
    assert generic == inits and len(inits) == 4
    for rel in inits:
        line = f'__version__ = "{current}"  # x-release-please-version'
        assert line in (ROOT / rel).read_text(), rel


def test_first_changelog_starts_at_v1():
    """Owner, 2026-12-18: the first changelog covers v1 only. bootstrap-sha is the main
    commit v1-poc branched from, so release-please reads only the commits after it."""
    config = json.loads((GITHUB / "release-please-config.json").read_text())
    sha = config["bootstrap-sha"]
    assert sha == "f6f649f912e2d8d94cb7ad8e03e5154db26ab6a8"
    git = ["git", "-C", str(ROOT)]
    present = subprocess.run(git + ["cat-file", "-e", f"{sha}^{{commit}}"],
                             capture_output=True)
    if present.returncode != 0:
        pytest.skip("v1's base commit is not in this checkout (shallow clone or no git)")
    ancestor = subprocess.run(git + ["merge-base", "--is-ancestor", sha, "HEAD"])
    head = subprocess.run(git + ["rev-parse", "HEAD"], capture_output=True, text=True)
    assert ancestor.returncode == 0 and head.stdout.strip() != sha


def test_version_flag_accepts_the_prerelease_form(tmp_path):
    pkg = tmp_path / "hosts" / "claude" / ".claude-plugin"
    pkg.mkdir(parents=True)
    (pkg / "plugin.json").write_text(json.dumps({"name": "gauge", "version": "1.0.0-beta.1"}))
    script = tmp_path / "scripts" / "build_release_zip.py"
    script.parent.mkdir()
    script.write_text(ZIP.read_text())
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    r = subprocess.run([sys.executable, str(script), "--host", "claude", "--version",
                        "1.0.0-beta.1", "--out", tmp_path / "dist"], env=env,
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r
    assert (tmp_path / "dist" / "gauge-claude-v1.0.0-beta.1.zip").is_file()


# AC 3: one zip per host holding exactly that host's committed package.
def zip_files(path):
    with zipfile.ZipFile(path) as z:
        return {i.filename: (z.read(i), bool((i.external_attr >> 16) & 0o111))
                for i in z.infolist() if not i.is_dir()}


def package_files(host):
    root = ROOT / "hosts" / host
    return {p.relative_to(root).as_posix(): (p.read_bytes(), os.access(p, os.X_OK))
            for p in sorted(root.rglob("*")) if p.is_file()}


@pytest.mark.parametrize("host", HOSTS)
def test_zip_holds_exactly_the_committed_package(tmp_path, host):
    r = run("--host", host, "--version", version(), "--out", tmp_path)
    assert r.returncode == 0, r
    out = tmp_path / f"gauge-{host}-v{version()}.zip"
    assert sorted(p.name for p in tmp_path.iterdir()) == [out.name]
    assert zip_files(out) == package_files(host)


def test_zip_is_deterministic(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    for d in (a, b):
        assert run("--host", "codex", "--version", version(), "--out", d).returncode == 0
    name = f"gauge-codex-v{version()}.zip"
    assert (a / name).read_bytes() == (b / name).read_bytes()


def test_unknown_host_exits_2(tmp_path):
    r = run("--host", "vscode", "--version", version(), "--out", tmp_path)
    assert r.returncode == 2, r
    assert not list(tmp_path.iterdir())


def test_missing_package_manifest_exits_2(tmp_path):
    import shutil
    fake = tmp_path / "repo"
    shutil.copytree(ROOT / "scripts", fake / "scripts")
    shutil.copytree(ROOT / "hosts" / "claude", fake / "hosts" / "claude")
    (fake / "hosts" / "claude" / ".claude-plugin" / "plugin.json").unlink()
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    r = subprocess.run([sys.executable, str(fake / "scripts" / "build_release_zip.py"),
                        "--host", "claude", "--version", "0.0.0", "--out", tmp_path / "d"],
                       env=env, capture_output=True, text=True, timeout=60)
    assert r.returncode == 2, r
    assert "Traceback" not in r.stderr and "plugin.json" in r.stderr
    assert not (tmp_path / "d").exists()


def test_version_mismatch_exits_2(tmp_path):
    r = run("--host", "claude", "--version", "9.9.9", "--out", tmp_path)
    assert r.returncode == 2, r
    assert "9.9.9" in r.stderr
    assert not list(tmp_path.iterdir())


# AC 4: --smoke-test extracts, checks the manifest, runs the CLI's --help.
@pytest.mark.parametrize("host", HOSTS)
def test_smoke_test_passes_a_good_zip(tmp_path, host):
    assert run("--host", host, "--version", version(), "--out", tmp_path).returncode == 0
    r = run("--host", host, "--smoke-test", tmp_path / f"gauge-{host}-v{version()}.zip")
    assert r.returncode == 0, r


def rezip(src, dst, drop=(), replace=None):
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(dst, "w") as zout:
        for info in zin.infolist():
            if info.filename in drop:
                continue
            data = zin.read(info)
            if replace and info.filename in replace:
                data = replace[info.filename]
            zout.writestr(info, data)


@pytest.mark.parametrize("host,manifest", [
    ("claude", ".claude-plugin/plugin.json"),
    ("codex", "plugins/gauge/.codex-plugin/plugin.json"),
    ("copilot", ".plugin/plugin.json")])
def test_smoke_test_fails_a_zip_missing_its_manifest(tmp_path, host, manifest):
    assert run("--host", host, "--version", version(), "--out", tmp_path).returncode == 0
    good = tmp_path / f"gauge-{host}-v{version()}.zip"
    bad = tmp_path / "bad.zip"
    rezip(good, bad, drop={manifest})
    r = run("--host", host, "--smoke-test", bad)
    assert r.returncode != 0, r
    assert "manifest" in r.stdout + r.stderr


def test_smoke_test_fails_a_zip_whose_manifest_is_not_gauges(tmp_path):
    assert run("--host", "copilot", "--version", version(), "--out", tmp_path).returncode == 0
    good = tmp_path / f"gauge-copilot-v{version()}.zip"
    bad = tmp_path / "bad.zip"
    rezip(good, bad, replace={".plugin/plugin.json": b'{"name": "servo", "version": "1"}'})
    r = run("--host", "copilot", "--smoke-test", bad)
    assert r.returncode != 0, r
    assert "manifest" in r.stdout + r.stderr


@pytest.mark.parametrize("content", [None, b"not a zip"])
def test_smoke_test_fails_a_missing_or_corrupt_zip(tmp_path, content):
    path = tmp_path / "gauge-claude-v0.0.0.zip"
    if content is not None:
        path.write_bytes(content)
    r = run("--host", "claude", "--smoke-test", path)
    assert r.returncode == 1, r
    assert r.stdout.startswith("FAIL:") and "Traceback" not in r.stderr


def test_smoke_test_fails_a_zip_whose_cli_is_broken(tmp_path):
    assert run("--host", "claude", "--version", version(), "--out", tmp_path).returncode == 0
    good = tmp_path / f"gauge-claude-v{version()}.zip"
    bad = tmp_path / "bad.zip"
    rezip(good, bad, replace={"gauge/cli.py": b"raise SystemExit(3)\n"})
    r = run("--host", "claude", "--smoke-test", bad)
    assert r.returncode != 0, r


# AC 5: release.yml runs release-please on pushes to main; on a release it builds,
# smoke-tests and uploads the three zips, and no alias zip.
def test_release_workflow():
    wf = (GITHUB / "workflows" / "release.yml").read_text()
    assert re.search(r'^"on":\n  push:\n    branches: \[main\]$', wf, re.M)
    assert "uses: googleapis/release-please-action@" in wf
    assert "config-file: .github/release-please-config.json" in wf
    assert "manifest-file: .github/.release-please-manifest.json" in wf
    assert "if: needs.release-please.outputs.release_created == 'true'" in wf
    assert "if: false" not in wf
    zips = set(re.findall(r"dist/([^\"\n]*?)\.zip", wf))
    assert zips == {f"gauge-{h}-v${{{{ env.VERSION }}}}" for h in HOSTS}, zips
    for host in HOSTS:
        assert re.search(rf"build_release_zip\.py\s+\\?\s*--host {host}\s+\\?\s*--version", wf)
        assert re.search(rf"--host {host}\s+\\?\s*--smoke-test", wf)
    upload = wf[wf.index("gh release upload"):]
    for host in HOSTS:
        assert f"dist/gauge-{host}-v" in upload


# AC 6: nothing tags or releases by hand.
def test_nothing_tags_or_releases_by_hand():
    for path in (GITHUB / "workflows").glob("*.yml"):
        text = path.read_text()
        assert "git tag" not in text and "gh release create" not in text, path
    for path in (ROOT / "scripts").glob("*.py"):
        text = path.read_text()
        assert "git tag" not in text and "gh release" not in text, path

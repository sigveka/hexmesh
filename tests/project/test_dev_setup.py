#        _.-------._
#    .-''     |     ''-.
#  .'  \      |      /  '.     _                                         _
# /     +-----+-----+     \   | |__   ___  __  __  _ __ ___   ___  ___  | |__
# |     |     |     |     |   | '_ \ / _ \ \ \/ / | '_ ` _ \ / _ \/ __| | '_ \
# |-----+-----+-----+-----|   | | | |  __/  >  <  | | | | | |  __/\__ \ | | | |
# |     |     |     |     |   |_| |_|\___| /_/\_\ |_| |_| |_|\___||___/ |_| |_|
# \     +-----+-----+     /
#  '.  /      |      \  .'    structured all-hex meshes for pipe networks
#    '-..     |     ..-'
#        '---------'
#
"""
The developer's setup, ``tools/dev_setup.py`` (decision 0081 D; task
0256): it reads the ``dev`` pins, plans only what is missing, reports the
tools it doesn't install, and in a temporary clone a dry run changes
nothing while a second real run finds nothing to change.  No pip runs.
"""

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("dev_setup", ROOT / "tools/dev_setup.py")
dev = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dev)

FRESH = {"exists": False, "versions": {"ruff": None, "mypy": None}, "editable": False}
READY = {"exists": True, "versions": {"ruff": "0.17.6", "mypy": "2.4.1"}, "editable": True}
WANT = {"ruff": "0.17.6", "mypy": "2.4.1"}


def test_the_pins_are_the_dev_extras():
    pins = dev.pins()
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert {"ruff", "mypy"} <= set(pins)
    for name, version in pins.items():
        assert f'"{name}=={version}' in text
    assert ("scipy-stubs" in pins) == (sys.version_info >= (3, 12))


def test_a_fresh_checkout_gets_the_venv_the_install_and_the_hooks(tmp_path):
    todo = dev.actions(FRESH, WANT, None, tmp_path / "v")
    assert [what.split(" (")[0] for what, _ in todo] == [
        f"make the venv {tmp_path / 'v'}", 'pip install -e ".[dev]"', "turn on the hooks"]
    assert todo[1][1][-4:] == ["install", "-q", "-e", ".[dev]"]
    assert todo[2][1] == ["git", "config", "core.hooksPath", "tools/hooks"]


def test_a_ready_checkout_changes_nothing(tmp_path):
    assert dev.actions(READY, WANT, "tools/hooks", tmp_path / "v") == []
    assert dev.actions(READY, WANT, None, tmp_path / "v", with_hooks=False) == []


def test_a_stale_pin_reinstalls_and_says_which(tmp_path):
    stale = {**READY, "versions": {"ruff": "0.16.0", "mypy": None}}
    (what, _), = dev.actions(stale, WANT, "tools/hooks", tmp_path / "v")
    assert "ruff 0.16.0 (pinned 0.17.6); mypy missing (pinned 2.4.1)" in what
    other = {**READY, "editable": False}
    (what, _), = dev.actions(other, WANT, "tools/hooks", tmp_path / "v")
    assert "hexmesh not installed from this checkout" in what


def test_a_missing_venv_is_reported_as_missing(tmp_path):
    assert dev.venv_state(tmp_path / "none", ["ruff"]) == {
        "exists": False, "versions": {"ruff": None}, "editable": False}


def test_essens_is_compared_with_the_site_builds_pin():
    assert dev.essens_pinned() and dev.essens_pinned().count(".") == 2


@pytest.fixture
def clone(tmp_path, monkeypatch):
    """A temporary git checkout with what the script reads, and no outside
    tools (gh, essens, docker), so the report is the same everywhere."""
    if not shutil.which("git"):
        pytest.skip("no git")
    repo = tmp_path / "repo"
    for rel in ("pyproject.toml", "tools/local_check.py", ".github/workflows/site-build.yml"):
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, repo / rel)
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    monkeypatch.setattr(dev, "ROOT", repo)
    real = shutil.which
    monkeypatch.setattr(dev.shutil, "which",
                        lambda name: None if name in ("gh", "essens", "docker") else real(name))
    monkeypatch.delenv("HEXMESH_OPENFOAM", raising=False)
    return repo


def _hooks(repo):
    return subprocess.run(["git", "config", "--get", "core.hooksPath"], cwd=repo,
                          capture_output=True, text=True).stdout.strip()


def test_a_dry_run_reports_and_changes_nothing(clone, capsys):
    assert dev.main(["--dry-run", "--venv", "v"]) == 0
    out = capsys.readouterr().out
    assert "would make the venv v" in out and 'would pip install -e ".[dev]"' in out
    assert "would turn on the hooks (core.hooksPath unset -> tools/hooks)" in out
    for tool in ("gmsh", "Essens: not found", "OpenFOAM runner: none", "gh: not found"):
        assert tool in out, tool
    assert "source v/bin/activate" in out or "v\\Scripts\\activate" in out
    assert not (clone / "v").exists() and _hooks(clone) == ""


def test_run_twice_the_second_run_changes_nothing(clone, capsys, monkeypatch):
    """The venv's state is faked as ready (no pip here); the hooks are set
    for real, in the clone's own .git/config."""
    monkeypatch.setattr(dev, "venv_state", lambda venv, names, root=None:
                        {**READY, "versions": dict(dev.pins())})
    assert dev.main(["--venv", "v"]) == 0
    assert "turn on the hooks" in capsys.readouterr().out and _hooks(clone) == "tools/hooks"
    assert dev.main(["--venv", "v"]) == 0
    assert "setup: nothing to change" in capsys.readouterr().out


def test_the_venv_is_git_ignored():
    assert ".venv/" in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()

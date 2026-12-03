"""validation/tools/housekeeping.py: clean-up that never stops a run, and
the synced-folder warning (task 0208)."""

import importlib.util
import os
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "housekeeping", ROOT / "validation/tools/housekeeping.py")
house = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(house)


def _tree(tmp_path):
    d = tmp_path / "1.5" / "uniform" / "functionObjects"
    d.mkdir(parents=True)
    (d / "functionObjectProperties").write_text("x", encoding="utf-8")
    return tmp_path / "1.5"


def _failing(monkeypatch, n):
    """``_rmtree`` raises WinError 5's PermissionError *n* times, then works."""
    real, calls = house._rmtree, []

    def flaky(path):
        calls.append(path)
        if len(calls) <= n:
            raise PermissionError(13, "Access is denied", str(path))
        real(path)
    monkeypatch.setattr(house, "_rmtree", flaky)
    return calls


def test_a_clean_up_that_fails_twice_then_works(tmp_path, monkeypatch, capsys):
    t = _tree(tmp_path)
    calls = _failing(monkeypatch, 2)
    assert house.tidy(t, wait=0) and not t.exists() and len(calls) == 3
    assert capsys.readouterr().err == ""


def test_a_clean_up_that_keeps_failing_warns_once_and_goes_on(tmp_path, monkeypatch, capsys):
    t = _tree(tmp_path)
    _failing(monkeypatch, 99)
    assert house.tidy(t, wait=0) is False and t.exists()          # no exception
    err = capsys.readouterr().err
    assert "couldn't delete" in err and "the run goes on" in err and "OneDrive" in err
    assert house.tidy(t, wait=0) is False
    assert capsys.readouterr().err == ""                          # once per folder


def test_a_fresh_start_that_cannot_clear_its_folder_says_why(tmp_path, monkeypatch):
    t = _tree(tmp_path)
    _failing(monkeypatch, 99)
    with pytest.raises(OSError, match="before a fresh start.*synced folder"):
        house.remove(t, wait=0)


@pytest.mark.skipif(getattr(os, "geteuid", lambda: 1)() == 0, reason="root ignores permissions")
def test_a_read_only_folder_is_made_writable_and_removed(tmp_path):
    """Read-only folders and files: on Windows ``chmod(0o555)`` sets the
    read-only attribute, which makes ``rmdir`` fail with WinError 5, as
    a folder written through Docker Desktop's share may (task 0208); on
    POSIX a read-only folder stops deleting what is inside it."""
    t = _tree(tmp_path)
    (t / "uniform" / "functionObjects" / "functionObjectProperties").chmod(0o444)
    for p in (t / "uniform" / "functionObjects", t / "uniform", t):
        p.chmod(0o555)
    try:
        assert house.tidy(t, wait=0) and not t.exists()
    finally:
        for p in (t / "uniform" / "functionObjects", t / "uniform", t):
            if p.exists():
                p.chmod(0o755)


def test_synced_folders_are_found_by_their_roots(tmp_path):
    home, od = tmp_path / "home", tmp_path / "home" / "OneDrive - Org"
    env = {"OneDriveCommercial": str(od)}
    find = lambda p: house.synced_folder(p, env=env, home=home)          # noqa: E731
    assert find(od / "work" / "runs" / "bend") == "OneDrive"
    assert find(home / "Dropbox" / "runs") == "Dropbox"
    assert find(home / "Library" / "CloudStorage" / "GoogleDrive-x" / "r") == "a cloud folder"
    assert find(home / "hexmesh-runs") is None and find(tmp_path / "elsewhere") is None
    assert house.synced_folder(home / "x", env={}, home=home) is None
    msg = house.synced_warning("OneDrive")
    assert "OneDrive" in msg and "hexmesh-runs" in msg and "--dir" in msg

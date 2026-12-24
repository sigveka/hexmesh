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
The local check (decision 0055; task 0178): its runner choice, the skip
path without one, the pre-push hook's path filter, and how a level is
compared with its stored values.  No OpenFOAM, no Docker.
"""

import importlib.util
import io
import json
import pathlib
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
PREFIX = "hexmesh-local-check-"
_spec = importlib.util.spec_from_file_location("local_check", ROOT / "tools/local_check.py")
lc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lc)


@pytest.fixture(autouse=True)
def _temp_in_tmp_path(monkeypatch, tmp_path):
    """The check's own temporary directory lands in *tmp_path*, not the
    system's (task 0195)."""
    monkeypatch.setattr(lc.tempfile, "tempdir", str(tmp_path))


# --- the runner ---------------------------------------------------------------------

def test_the_environment_variable_wins():
    assert lc.pick_runner({"HEXMESH_OPENFOAM": "path"}, docker=lambda: True) == "path"


def test_docker_when_it_answers_else_none():
    assert lc.pick_runner({}, docker=lambda: True) == lc.DOCKER_RUNNER
    assert lc.pick_runner({}, docker=lambda: False) is None


def test_docker_absent_does_not_answer(monkeypatch):
    monkeypatch.setattr(lc.shutil, "which", lambda name: None)
    assert lc.docker_answers() is False


@pytest.mark.parametrize("require, code", [(False, 0), (True, 1)])
def test_no_runner_skips_the_openfoam_steps(monkeypatch, capsys, require, code):
    monkeypatch.delenv("HEXMESH_OPENFOAM", raising=False)
    monkeypatch.setattr(lc, "docker_answers", lambda: False)
    ran = []
    monkeypatch.setattr(lc, "STEPS", tuple(
        (k, t, lambda *a, k=k: ran.append(k) or (lc.PASS, "ran"), needs)
        for k, t, _, needs in lc.STEPS))
    assert lc.main(["--steps", "abcd"] + (["--require"] if require else [])) == code
    out = capsys.readouterr().out
    assert ran == ["d"]                                   # the card step needs no OpenFOAM
    assert out.count("no OpenFOAM runner") >= 3
    assert ("FAILED" if require else "passed (3 skipped)") in out


# --- the pre-push hook's filter -------------------------------------------------------

@pytest.mark.parametrize("files, hits", [
    (["README.md", "docs/GUIDE.md"], []),
    (["hexmesh/study/openfoam.py"], ["hexmesh/study/openfoam.py"]),
    (["hexmesh/assembly/_output.py", "hexmesh/assembly/tee.py"], ["hexmesh/assembly/_output.py"]),
    (["validation/poiseuille/run.py", ""], ["validation/poiseuille/run.py"]),
    (["hexmesh/studyx.py", "tools/validation/x"], []),
    (["?"], ["?"]),                                       # the hook couldn't list them
])
def test_the_hook_runs_the_check_only_for_watched_paths(files, hits):
    assert lc.touched(files) == hits


def test_a_failed_run_keeps_its_logs_but_no_empty_directory(monkeypatch, capsys, tmp_path):
    """``--require`` without a runner fails with no log written: nothing to
    keep, so no empty directory is left (task 0195).  A step that wrote a
    log keeps it."""
    monkeypatch.delenv("HEXMESH_OPENFOAM", raising=False)
    monkeypatch.setattr(lc, "docker_answers", lambda: False)
    assert lc.main(["--steps", "a", "--require"]) == 1
    assert list(tmp_path.glob(PREFIX + "*")) == []
    assert "logs kept" not in capsys.readouterr().out

    def writes_a_log(runner, tmp, args):
        (tmp / "x.log").write_text("why", encoding="utf-8")
        return lc.FAIL, "failed"
    monkeypatch.setattr(lc, "STEPS", (("d", "a step", writes_a_log, False),))
    assert lc.main(["--steps", "d"]) == 1
    kept = list(tmp_path.glob(PREFIX + "*"))
    assert len(kept) == 1 and (kept[0] / "x.log").exists()
    assert f"logs kept in {kept[0]}" in capsys.readouterr().out


def test_if_touched_says_not_needed(monkeypatch, capsys):
    monkeypatch.setattr(lc.sys, "stdin", io.StringIO("README.md\nCHANGELOG.md\n"))
    monkeypatch.setattr(lc, "pick_runner", lambda: pytest.fail("the check ran"))
    assert lc.main(["--if-touched"]) == 0
    assert "not needed" in capsys.readouterr().out


def test_python_files_outside_the_watched_paths_run_steps_s_l_and_t_only(monkeypatch, capsys):
    """ce6de5f broke CI's 3.11 jobs from docs/gallery/build.py, which no
    OpenFOAM step watches (task 0194); the lint (task 0209) and the type
    check (task 0211) run there too."""
    monkeypatch.setattr(lc.sys, "stdin", io.StringIO("README.md\ndocs/gallery/build.py\n"))
    monkeypatch.setattr(lc, "pick_runner", lambda: None)
    ran = []
    monkeypatch.setattr(lc, "STEPS", tuple(
        (k, t, lambda *a, k=k: ran.append(k) or (lc.PASS, "ran"), needs)
        for k, t, _, needs in lc.STEPS))
    assert lc.main(["--if-touched"]) == 0
    assert ran == ["s", "l", "t"]
    assert "docs/gallery/build.py; steps s, l and t only" in capsys.readouterr().out


# --- step s: syntax at the Python floor (task 0194) ---------------------------------

def test_the_floor_is_requires_python():
    assert lc.python_floor() == "py311"


needs_ruff = pytest.mark.skipif(lc.ruff_argv() is None, reason="ruff isn't installed (dev)")


@needs_ruff
@pytest.mark.parametrize("source, why", [
    ('d = {"a": 1}\nx = f"{d["a"]}"\n', "reuse outer quote character in f-strings"),  # 3.12, ce6de5f
    ("type X = int\n", "`type` alias statement"),                                     # 3.12
    ("def f[T = int](x: T) -> T:\n    return x\n", "default type for a type parameter"),  # 3.13
    ("try:\n    pass\nexcept ValueError, TypeError:\n    pass\n", "must be parenthesized"),  # 3.14
])
def test_a_planted_construct_newer_than_the_floor_fails(tmp_path, source, why):
    planted = tmp_path / "planted.py"
    planted.write_text(source, encoding="utf-8")
    rc, report = lc.syntax_errors([str(planted)])
    assert rc == 1 and "invalid-syntax" in report and why in report, report


@needs_ruff
def test_lint_is_not_checked_only_syntax(tmp_path):
    ok = tmp_path / "ok.py"
    ok.write_text("import os\nx = f'{1}'\n", encoding="utf-8")       # F401 under ruff's defaults
    assert lc.syntax_errors([str(ok)]) == (0, "All checks passed!")


@needs_ruff
def test_every_python_file_parses_at_the_floor():
    status, detail = lc.step_syntax(None, None, None)
    assert status == lc.PASS, detail


@pytest.mark.posix_only
def test_the_hook_passes_the_pushed_files(tmp_path):
    """The hook itself: a push of a commit that changes a watched path
    reaches the check's filter (here a stand-in that prints its input)."""
    if not shutil.which("git"):
        pytest.skip("no git")
    repo = tmp_path / "repo"
    (repo / "tools" / "hooks").mkdir(parents=True)
    shutil.copy(ROOT / "tools/hooks/pre-push", repo / "tools/hooks/pre-push")
    (repo / "tools" / "local_check.py").write_text(
        "import sys; print('ARGS', sys.argv[1:]); print('GOT', sorted(sys.stdin.read().split()))",
        encoding="utf-8")
    git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run([*git[:3], "init", "-q"], check=True)
    (repo / "a.txt").write_text("a", encoding="utf-8")
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-qm", "a"], check=True)
    base = subprocess.run([*git, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    (repo / "validation").mkdir()
    (repo / "validation" / "x.py").write_text("x", encoding="utf-8")
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-qm", "b"], check=True)
    head = subprocess.run([*git, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    out = subprocess.run(["sh", "tools/hooks/pre-push"], cwd=repo, capture_output=True, text=True,
                         input=f"refs/heads/main {head} refs/heads/next {base}\n")
    assert out.returncode == 0 and "GOT ['validation/x.py']" in out.stdout
    assert "ARGS ['--before-push', '--files-from', '-']" in out.stdout      # task 0256


# --- step l: the lint (task 0209) -------------------------------------------------------

def test_the_lint_reads_pyproject_rules_on_the_four_areas():
    """Not ``--isolated`` (step s's): the rules and ignores are
    ``pyproject.toml``'s, which CI's lint job reads too."""
    if lc.ruff_argv() is None:
        pytest.skip("ruff isn't installed (dev)")
    argv = lc.lint_argv()
    assert "--isolated" not in argv and "--select" not in argv
    assert argv[-4:] == ["hexmesh", "validation", "tools", "tests"]
    rules = lc.tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert rules["tool"]["ruff"]["lint"]["select"] == ["F", "B"]


def test_ci_lints_what_the_local_check_lints():
    """CI's lint job and step l check the same paths, and the job installs
    the ruff that ``dev`` pins (one pin in pyproject.toml)."""
    ci = (ROOT / ".github/workflows/tests.yml").read_text(encoding="utf-8")
    assert f"ruff check --output-format github {' '.join(lc.LINT_PATHS)}" in ci
    assert "grep -o 'ruff==[0-9.]*' pyproject.toml" in ci
    pins = [x for x in lc.tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
            ["project"]["optional-dependencies"]["dev"] if x.startswith("ruff")]
    assert len(pins) == 1 and pins[0].startswith("ruff==")


def test_lint_failure_names_the_findings(monkeypatch):
    out = ("hexmesh/x.py:1:8: F401 [*] `os` imported but unused\n"
           "tests/y.py:3:1: B007 Loop control variable `i` not used within loop body\n"
           "Found 2 errors.\n[*] 1 fixable with the `--fix` option.\n")
    monkeypatch.setattr(lc, "ruff_argv", lambda: ["ruff"])
    monkeypatch.setattr(lc.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(
        a[0], 1, stdout=out, stderr=""))
    status, detail = lc.step_lint(None, None, None)
    assert status == lc.FAIL
    assert detail.startswith("hexmesh/x.py:1:8: F401") and "tests/y.py:3:1: B007" in detail
    assert "Found" not in detail


@needs_ruff
def test_the_code_passes_the_lint():
    status, detail = lc.step_lint(None, None, None)
    assert status == lc.PASS, detail


# --- step t: the type check (task 0211) -------------------------------------------------

def test_the_type_check_reads_pyproject():
    """No paths or options on the command line: ``[tool.mypy]`` lists the
    packages (all of hexmesh) and the floor, which CI's job reads too."""
    if lc.mypy_argv() is None:
        pytest.skip("mypy isn't installed (dev)")
    argv = lc.types_argv()
    assert not any(a.endswith(".py") or a in ("-p", "--package", "hexmesh") for a in argv)
    conf = lc.tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["mypy"]
    assert "hexmesh" in conf["packages"] and conf["check_untyped_defs"] is True
    assert conf["python_version"] == f"{lc.python_floor()[2]}.{lc.python_floor()[3:]}"


def test_ci_type_checks_what_the_local_check_does():
    """CI's typecheck job runs mypy with the same configuration, at the
    floor, with the mypy that ``dev`` pins (one pin in pyproject.toml)."""
    ci = (ROOT / ".github/workflows/tests.yml").read_text(encoding="utf-8")
    assert "grep -o 'mypy==[0-9.]*' pyproject.toml" in ci
    assert "python -m mypy" in ci and 'python-version: "3.11"' in ci
    pins = [x for x in lc.tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
            ["project"]["optional-dependencies"]["dev"] if x.startswith("mypy")]
    assert len(pins) == 1 and pins[0].startswith("mypy==")


def test_type_check_failure_names_the_errors(monkeypatch):
    out = ("hexmesh/x.py:3: error: Item \"None\" of \"int | None\" has no attribute \"y\"  [union-attr]\n"
           "hexmesh/x.py:3: note: see the docs\n"
           "hexmesh/z.py:9: error: Missing return statement  [return]\n"
           "Found 2 errors in 2 files (checked 125 source files)\n")
    monkeypatch.setattr(lc, "mypy_argv", lambda: ["mypy"])
    monkeypatch.setattr(lc.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(
        a[0], 1, stdout=out, stderr=""))
    status, detail = lc.step_types(None, None, None)
    assert status == lc.FAIL
    assert detail.startswith("hexmesh/x.py:3: error:") and "hexmesh/z.py:9: error:" in detail
    assert "note:" not in detail and "Found" not in detail


# --- comparing a level with its stored values -------------------------------------------

def test_equal_within_the_tolerance_and_run_records_left_out():
    old = {"name": "a", "dp": 1.0, "cells": 10, "wall_s": 5.0, "environment": {"x": 1},
           "all": {"l2": 0.5, "max": [1.0, 2.0]}, "last_initial_residual": 3e-15}
    new = {**old, "dp": 1.0 + 5e-7, "wall_s": 9.0, "environment": {"x": 2},
           "last_initial_residual": 9e-15, "check_new_key": 1.0}
    assert lc.differences(new, old) == []


def test_differences_are_named():
    old = {"dp": 1.0, "cells": 10, "all": {"max": [1.0, 2.0]}, "gone": True}
    new = {"dp": 1.01, "cells": 11, "all": {"max": [1.0, 2.1]}}
    got = lc.differences(new, old)
    assert any(d.startswith("dp: 1.01, stored 1.0") for d in got)
    assert "cells: 11, stored 10" in got
    assert any(d.startswith("all.max.1:") for d in got)
    assert "gone: in the stored values only" in got


def test_compare_levels_by_name(tmp_path):
    stored = tmp_path / "stored.json"
    new = tmp_path / "new.json"
    stored.write_text(json.dumps({"levels": [{"name": "x_k1", "v": 1.0}]}), encoding="utf-8")
    new.write_text(json.dumps({"levels": [{"name": "x_k1", "v": 1.0},
                                          {"name": "y_k1", "v": 2.0}]}), encoding="utf-8")
    got = lc.compare_levels(new, stored, root=tmp_path)
    assert got == ["y_k1: not in stored.json"]


# --- before a push (task 0256) ----------------------------------------------------------

def test_a_missing_ruff_or_mypy_fails_and_names_the_setup(monkeypatch):
    monkeypatch.setattr(lc, "_tool", lambda module, venv=lc.VENV: None)
    for step in (lc.step_syntax, lc.step_lint, lc.step_types):
        status, detail = step(None, None, None)
        assert status == lc.FAIL and "python3 tools/dev_setup.py" in detail, step.__name__


def test_the_venvs_tools_serve_when_this_python_has_none(monkeypatch, tmp_path):
    monkeypatch.setattr(lc.importlib.util, "find_spec", lambda name: None)
    monkeypatch.setattr(lc.shutil, "which", lambda name: None)
    assert lc._tool("ruff", tmp_path / "none") is None
    monkeypatch.setattr(lc, "_in_venv", lambda module, venv: True)
    assert lc._tool("ruff", tmp_path / "v") == [str(lc._venv_python(tmp_path / "v")), "-m", "ruff"]


def test_a_broken_link_in_a_changed_record_fails(tmp_path):
    task = tmp_path / "docs" / "tasks" / "9999-x.md"
    task.parent.mkdir(parents=True)
    (tmp_path / "docs" / "tasks" / "README.md").write_text("# Tasks\n\n## Ground rules\n",
                                                           encoding="utf-8")
    task.write_text("[ok](README.md#ground-rules) [gone](9998-y.md) "
                    "[short](https://github.com/x/…/y)\n"
                    "`[wrapped\ncode](nowhere.md)` in a sentence.\n", encoding="utf-8")
    files = ["docs/tasks/9999-x.md", "hexmesh/x.py", "docs/tasks/gone.md"]
    assert [p.name for p in lc.page_files(files, tmp_path)] == ["9999-x.md"]
    assert sorted(lc.link_problems(files, tmp_path)) == [
        "docs/tasks/9999-x.md: 9998-y.md: no such file",
        "docs/tasks/9999-x.md: https://github.com/x/…/y: elided (…), so it leads nowhere"]


def test_a_hand_written_results_json_fails(tmp_path):
    stored = lc._load("stored", "validation/tools/results.py")
    data = {"case": "x", "format": stored.FORMAT, "version": stored.VERSION, "levels": [{"a": 1.5}]}
    good, bad = tmp_path / "validation/good/results.json", tmp_path / "validation/bad/results.json"
    for p in (good, bad):
        p.parent.mkdir(parents=True)
    good.write_text(stored.dumps(data), encoding="utf-8")
    bad.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    files = ["validation/good/results.json", "validation/bad/results.json",
             "validation/bad/case.json", "validation/bad/README.md"]
    assert lc.results_files(files) == files[:3]
    found = lc.hand_written(files, tmp_path)
    assert len(found) == 1 and found[0].startswith("validation/bad/results.json: not as "
                                                   "stored.dumps writes it")


def test_the_derived_step_runs_only_for_changed_results(tmp_path):
    args = type("A", (), {"files": ["docs/tasks/0256-x.md"]})()
    assert lc.step_derived(None, tmp_path, args) == (
        lc.PASS, "not needed: no results.json or case.json changed")
    assert lc.step_links(None, tmp_path, type("A", (), {"files": ["hexmesh/x.py"]})())[0] == lc.PASS
    for test, fix in lc.DERIVED:                       # each named test exists
        file, _, name = test.partition("::")
        assert (ROOT / file).is_file() and (not name or f"def {name}(" in
                                            (ROOT / file).read_text(encoding="utf-8")), test
        assert fix.startswith("python3 -m validation.tools.")


def test_another_pytest_stops_the_suite_step(monkeypatch, tmp_path):
    out = "101 python3 -m pytest -q\n202 pgrep -af pytest\n%d python3 -m pytest me\n" % lc.os.getpid()
    monkeypatch.setattr(lc.shutil, "which", lambda name: "/usr/bin/pgrep")
    monkeypatch.setattr(lc.subprocess, "run",
                        lambda *a, **k: subprocess.CompletedProcess(a, 0, stdout=out))
    assert lc.other_pytest() == ["101 python3 -m pytest -q"]
    args = type("A", (), {"files": ["hexmesh/x.py"]})()
    status, detail = lc.step_suite(None, tmp_path, args)
    assert status == lc.FAIL and detail.startswith("another pytest is running (101 ")


@pytest.mark.parametrize("files, tier", [
    (["docs/tasks/0256-x.md", "CHANGELOG.md"], "record"),
    (["docs/tasks/0256-x.md", "CONTRIBUTING.md"], "docs"),
    ([".github/workflows/tests.yml", "tools/promote.py", "pyproject.toml"], "project"),
    (["tools/promote.py", "tests/project/test_promote.py"], "suite"),
    (["docs/tasks/0256-x.md", "hexmesh/x.py"], "suite"),
    (["validation/poiseuille/run.py"], "suite"),
    (["?"], "suite")])
def test_the_suite_step_picks_its_tests_by_tier(monkeypatch, tmp_path, files, tier):
    """The design answer of 2026-12-23 (task 0256): record tests, docs
    tests, tests/project, or the whole fast suite."""
    cc = lc._load("ci_changes", "tools/ci_changes.py")
    want = {"record": list(cc.RECORD_TESTS), "docs": list(cc.DOCS_TESTS),
            "project": ["tests/project", *(t for t in cc.DOCS_TESTS
                                           if not t.startswith("tests/project/"))],
            "suite": []}[tier]
    ran = []
    monkeypatch.setattr(lc, "other_pytest", lambda: [])

    def fake(argv, log, env=None, timeout=3600):
        ran.append(argv)
        log.write_text("5 passed in 1.00s\n", encoding="utf-8")
        return 0
    monkeypatch.setattr(lc, "_run", fake)
    status, detail = lc.step_suite(None, tmp_path, type("A", (), {"files": files})())
    assert status == lc.PASS and ran[0][ran[0].index("-rfE") + 1:] == want
    assert detail.startswith(lc.suite_tests(files)[0])


def test_the_tools_tier_covers_every_docs_test():
    """A push of tools that also changes a page loses no page test."""
    cc = lc._load("ci_changes", "tools/ci_changes.py")
    _, tests = lc.suite_tests(["tools/promote.py", "CONTRIBUTING.md"])
    assert tests[0] == "tests/project"
    assert all(t.startswith("tests/project/") or t in tests for t in cc.DOCS_TESTS)


@pytest.mark.parametrize("files, extra, steps", [
    (["docs/tasks/0256-x.md"], [], "sltkwvf"),
    (["docs/tasks/0256-x.md"], ["--no-suite"], "sltkwv"),
    (["validation/poiseuille/run.py"], [], "sltkwvfabcde")])
def test_before_push_runs_its_steps_on_the_pushed_files(monkeypatch, capsys, tmp_path, files,
                                                        extra, steps):
    seen, got = [], []

    def fake(key):
        def step(runner, tmp, args):
            seen.append(key)
            got.append(args.files)
            return lc.PASS, "ok"
        return step
    monkeypatch.setattr(lc, "STEPS", tuple((k, t, fake(k), False) for k, t, _, _ in lc.STEPS))
    monkeypatch.setattr(lc, "pick_runner", lambda: None)
    listed = tmp_path / "files.txt"
    listed.write_text("\n".join([*files, "", files[0]]) + "\n", encoding="utf-8")
    assert lc.main(["--before-push", "--files-from", str(listed), *extra]) == 0
    assert "".join(seen) == steps and got[0] == files


# --- step w: the site, when a push can break it (task 0265) ---------------------

class _Args:
    def __init__(self, files, new=()):
        self.files, self.new = files, (None if new is None else list(new))


@pytest.mark.parametrize("files, new, hit", [
    (["docs/site.py"], [], True),
    (["essens.yaml"], [], True),
    (["docs/site/page.html.layout"], [], True),
    (["docs/x/SKILL.md"], ["docs/x/SKILL.md"], True),        # added
    (["docs/y/NEW.md"], ["docs/y/NEW.md"], True),            # renamed: --no-renames lists it added
    (["docs/guide/install.md"], [], False),                  # an edit: step k's
    (["hexmesh/x.py", "CHANGELOG.md"], [], False),
    (["docs/guide/install.md"], None, True),                 # --files-from: names only
])
def test_which_pushes_build_the_site(files, new, hit):
    assert bool(lc.site_reasons(files, None if new is None else new)) is hit


def test_an_edit_only_push_does_not_build(monkeypatch, tmp_path):
    monkeypatch.setattr(lc, "essens_says", lambda: pytest.fail("Essens asked"))
    status, detail = lc.step_site(None, tmp_path, _Args(["docs/guide/install.md"]))
    assert status == lc.PASS and detail.startswith("not needed")


def test_without_essens_the_step_passes_and_says_ci_builds(monkeypatch, tmp_path):
    monkeypatch.setattr(lc, "essens_says", lambda: None)
    monkeypatch.setattr(lc, "_run", lambda *a, **k: pytest.fail("built"))
    status, detail = lc.step_site(None, tmp_path, _Args(["docs/site.py"]))
    assert status == lc.PASS and "Essens isn't installed (CI builds the site)" in detail


def test_an_older_essens_passes_naming_both_versions(monkeypatch, tmp_path):
    monkeypatch.setattr(lc, "essens_says", lambda: "essens 0.1.7+dev.9d29b6a5b88d")
    monkeypatch.setattr(lc, "_run", lambda *a, **k: pytest.fail("built"))
    status, detail = lc.step_site(None, tmp_path, _Args(["essens.yaml"]))
    assert status == lc.PASS and "essens 0.1.7+dev.9d29b6a5b88d is older than the 0.1.9" in detail


def _fake_build(rc, text, seen):
    def run(argv, log, env=None, timeout=3600):
        seen.append(argv)
        out = pathlib.Path(argv[argv.index("--out") + 1])
        out.mkdir(parents=True)
        (out / "index.html").write_text("x", encoding="utf-8")
        log.write_text(text, encoding="utf-8")
        return rc
    return run


def test_a_failed_build_fails_with_essens_s_message_and_leaves_no_output(monkeypatch, tmp_path):
    seen = []
    text = ("site: 455 pages, commit abc\nsite: Essens 0.1.9, a release\n"
            "site: essens lint failed:\n{\"error\":{\"code\":\"AlreadyExists\",\"message\":"
            "\"duplicate document ids\"}}\n")
    monkeypatch.setattr(lc, "essens_says", lambda: "essens 0.1.9")
    monkeypatch.setattr(lc, "_run", _fake_build(1, text, seen))
    status, detail = lc.step_site(None, tmp_path, _Args(["docs/x/SKILL.md"], ["docs/x/SKILL.md"]))
    assert status == lc.FAIL and "essens lint failed: " in detail and "duplicate document ids" in detail
    assert str(tmp_path / "w-site.log") in detail
    assert seen[0][1:3] == ["docs/site.py", "--out"] and "--require-mmdc" not in seen[0]
    assert not (tmp_path / "w-site").exists()


def test_a_good_build_passes_with_its_page_count(monkeypatch, tmp_path):
    monkeypatch.setattr(lc, "essens_says", lambda: "essens 0.1.9")
    monkeypatch.setattr(lc, "_run", _fake_build(0, "site: 452 pages, commit abc\n", []))
    status, detail = lc.step_site(None, tmp_path, _Args(["docs/guide/a.md"], None))
    assert status == lc.PASS and detail.endswith("452 pages, commit abc")
    assert "every .md counted as new" in detail and not (tmp_path / "w-site").exists()


def test_new_paths_lists_added_files_only(monkeypatch):
    def run(argv, **kw):
        out = "base\n" if argv[1] == "merge-base" else "A\tdocs/new.md\nM\tdocs/old.md\nD\tdocs/gone.md\n"
        return subprocess.CompletedProcess(argv, 0, out, "")
    monkeypatch.setattr(lc.subprocess, "run", run)
    assert lc.new_paths() == ["docs/new.md"]

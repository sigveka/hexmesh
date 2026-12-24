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
``tools/promote.py`` (decision 0052; task 0156): main moves only to a
commit whose newest ``tests`` run is green, by a fast-forward.  ``git``
and ``gh`` are faked: no network, no push.
"""

import importlib.util
import json
import pathlib
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("promote", ROOT / "tools" / "promote.py")
promote = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(promote)

SHA, MAIN = "a" * 40, "b" * 40
GREEN = [{"name": n, "status": "completed", "conclusion": "success"}
         for n in ("ubuntu-latest, Python 3.11", "windows-latest, Python 3.x")]


class Fake:
    """``git`` and ``gh`` answers, and the commands asked."""

    def __init__(self, runs=None, jobs=GREEN, ancestor=True, main=MAIN):
        self.runs = [{"databaseId": 7, "status": "completed", "conclusion": "success",
                      "createdAt": "2026-11-13T09:00:00Z", "headBranch": "next",
                      "event": "push"}] if runs is None else runs
        self.jobs, self.ancestor, self.main, self.calls = jobs, ancestor, main, []

    def __call__(self, argv):
        self.calls.append(argv)
        out, code = "", 0
        if argv[:2] == ["git", "rev-parse"]:
            out = self.main if argv[-1] == "origin/main" else SHA
        elif argv[:3] == ["gh", "run", "list"]:
            out = json.dumps(self.runs)
        elif argv[:3] == ["gh", "run", "view"]:
            out = json.dumps({"jobs": self.jobs})
        elif argv[:3] == ["git", "merge-base", "--is-ancestor"]:
            code = 0 if self.ancestor else 1
        return subprocess.CompletedProcess(argv, code, out, "")

    @property
    def pushed(self):
        return [c for c in self.calls if c[:2] == ["git", "push"]]


def test_a_green_fast_forward_is_pushed_to_main():
    fake = Fake()
    lines = promote.promote("aaaa", run=fake)
    assert fake.pushed == [["git", "push", "origin", f"{SHA}:refs/heads/main"]]
    assert "run 7 (next, push) green, a full run, 2 jobs" in lines[0] and lines[-1] == "pushed: main is aaaaaaa"


def test_dry_run_checks_but_does_not_push():
    fake = Fake()
    assert promote.promote("aaaa", dry_run=True, run=fake)[-1].startswith("dry run")
    assert not fake.pushed


@pytest.mark.parametrize("fake, says", [
    (Fake(runs=[]), "no tests.yml run on aaaaaaa: push it to next first"),
    (Fake(runs=[{"databaseId": 8, "status": "in_progress", "conclusion": None,
                 "createdAt": "2026-11-13T10:00:00Z", "headBranch": "next", "event": "push"}]),
     "run 8 on aaaaaaa is in_progress: gh run watch 8"),
    (Fake(jobs=[*GREEN[:1], {"name": "windows-latest, Python 3.x", "status": "completed",
                             "conclusion": "failure"}]),
     "windows-latest, Python 3.x: failure"),
    (Fake(jobs=[]), "no jobs"),
    (Fake(ancestor=False), "doesn't descend from origin/main"),
])
def test_refused_with_the_reason(fake, says):
    with pytest.raises(promote.Refused, match=says.replace("(", r"\(").replace(")", r"\)")):
        promote.promote("aaaa", run=fake)
    assert not fake.pushed


def test_the_newest_run_decides():
    """A green run, then a failed rerun: the rerun is what counts."""
    old = {"databaseId": 1, "status": "completed", "conclusion": "success",
           "createdAt": "2026-11-13T08:00:00Z", "headBranch": "next", "event": "push"}
    new = {**old, "databaseId": 2, "conclusion": "failure", "createdAt": "2026-11-13T09:00:00Z"}
    with pytest.raises(promote.Refused, match="run 2 on aaaaaaa isn't green"):
        promote.promote("aaaa", run=Fake(runs=[old, new], jobs=[]))


def test_already_main_pushes_nothing():
    fake = Fake(main=SHA)
    assert promote.promote("aaaa", run=fake)[-1].endswith("already there")
    assert not fake.pushed


def test_main_exits_1_and_says_refused(capsys):
    assert promote.main(["aaaa"], run=Fake(runs=[])) == 1
    assert capsys.readouterr().err.startswith("refused: no tests.yml run")


def test_ci_runs_on_next_and_pull_requests_not_on_main():
    """One run per commit (task 0161): CI tests a commit on ``next``; ``main``
    takes it by promotion, behind branch protection, without a second run."""
    ci = (ROOT / ".github/workflows/tests.yml").read_text(encoding="utf-8")
    on = ci.split("\non:\n", 1)[1].split("\njobs:", 1)[0]
    code = "\n".join(line.split("#", 1)[0] for line in on.splitlines())   # comments out
    assert "branches: [next]" in code and "pull_request:" in code
    assert "main" not in code


# --- a record-only run (decision 0066; task 0215) ------------------------------

def _job(name, conclusion):
    return {"name": name, "status": "completed", "conclusion": conclusion}


MATRIX = ["ubuntu-latest, Python 3.11", "windows-latest, Python 3.x"]
RECORD_ONLY = [_job("changes", "success"), _job("lint (ruff)", "success"),
               _job("typecheck (mypy)", "skipped"), *[_job(n, "skipped") for n in MATRIX],
               _job("records (Ubuntu, Python 3.x)", "success"), _job("tests passed", "success")]


def test_a_record_only_run_with_its_gate_is_promoted():
    fake = Fake(jobs=RECORD_ONLY)
    lines = promote.promote("aaaa", run=fake)
    assert "green, a record-only run, 4 jobs, 3 skipped" in lines[0]
    assert fake.pushed


DOCS = [_job("changes", "success"), _job("lint (ruff)", "success"),
        _job("typecheck (mypy)", "skipped"), *[_job(n, "skipped") for n in MATRIX],
        _job("records (Ubuntu, Python 3.x)", "skipped"), _job("docs (Ubuntu, Python 3.x)", "success"),
        _job("site build / build", "success"), _job("tests passed", "success")]


def test_a_docs_run_is_promoted_and_named():
    """Decision 0071 point 5: promote says which kind it promoted."""
    fake = Fake(jobs=DOCS)
    assert "green, a docs run, 5 jobs, 4 skipped" in promote.promote("aaaa", run=fake)[0]
    assert fake.pushed


def test_a_full_run_with_its_gate_is_promoted():
    full = [_job(j["name"], "success" if j["name"] != "records (Ubuntu, Python 3.x)" else "skipped")
            for j in RECORD_ONLY]
    fake = Fake(jobs=full)
    assert "green, a full run, 6 jobs, 1 skipped" in promote.promote("aaaa", run=fake)[0]
    assert fake.pushed


@pytest.mark.parametrize("jobs, says", [
    ([*RECORD_ONLY[:-1], _job("tests passed", "failure")], "tests passed: failure"),
    (RECORD_ONLY[:-1], "typecheck \\(mypy\\): skipped"),            # an old run: no gate
    ([*RECORD_ONLY[:1], _job("lint (ruff)", "cancelled"), *RECORD_ONLY[2:]],
     "lint \\(ruff\\): cancelled"),                                     # a gate can't excuse it
])
def test_skips_count_only_behind_a_green_gate(jobs, says):
    fake = Fake(jobs=jobs)
    with pytest.raises(promote.Refused, match=says):
        promote.promote("aaaa", run=fake)
    assert not fake.pushed


# --- macOS out of the gate (decision 0083; task 0264) ---------------------------

FULL = [_job("changes", "success"), _job("lint (ruff)", "success"),
        _job("typecheck (mypy)", "success"), *[_job(n, "success") for n in MATRIX],
        _job("records (Ubuntu, Python 3.x)", "skipped"), _job("tests passed", "success")]
RUN = {"databaseId": 9, "status": "completed", "conclusion": "failure",
       "createdAt": "2026-12-24T09:00:00Z", "headBranch": "next", "event": "push"}


def _mac(conclusion, status="completed"):
    return {"name": "macos-latest, Python 3.11", "status": status, "conclusion": conclusion}


@pytest.mark.parametrize("mac, says", [
    (_mac("failure"), "macos-latest, Python 3.11: failed: open a task"),
    (_mac("cancelled"), "macos-latest, Python 3.11: cancelled: no runner"),
])
def test_a_macos_failure_or_cancellation_is_promoted_and_said(mac, says):
    fake = Fake(runs=[RUN], jobs=[*FULL, mac])
    lines = promote.promote("aaaa", run=fake)
    assert fake.pushed and "a full run, 6 jobs, 1 skipped" in lines[0]
    assert any(line.startswith(says) and line.endswith("not counted for main") for line in lines)


def test_a_run_still_waiting_for_a_macos_runner_is_promoted_once_the_gate_passed():
    fake = Fake(runs=[{**RUN, "status": "in_progress", "conclusion": None}],
                jobs=[*FULL, _mac(None, status="queued")])
    lines = promote.promote("aaaa", run=fake)
    assert fake.pushed and "macos-latest, Python 3.11: still queued, not counted for main" in lines


def test_a_non_macos_failure_is_still_refused_whatever_macos_did():
    jobs = [*FULL[:3], _job(MATRIX[0], "failure"), *FULL[4:5], _job("tests passed", "failure"),
            _mac("success")]
    with pytest.raises(promote.Refused, match="ubuntu-latest, Python 3.11: failure"):
        promote.promote("aaaa", run=Fake(runs=[RUN], jobs=jobs))


@pytest.mark.parametrize("mac", [_mac("cancelled"), _mac("failure")])
def test_a_release_refuses_a_run_without_macos_green(mac):
    fake = Fake(runs=[RUN], jobs=[*FULL, mac])
    with pytest.raises(promote.Refused, match="a release needs macOS green too"):
        promote.promote("aaaa", run=fake, release=True)
    assert not fake.pushed


def test_a_release_waits_for_macos_to_finish():
    fake = Fake(runs=[{**RUN, "status": "in_progress", "conclusion": None}], jobs=[*FULL, _mac(None, "queued")])
    with pytest.raises(promote.Refused, match="is in_progress"):
        promote.promote("aaaa", run=fake, release=True)


def test_a_release_with_macos_green_is_promoted_and_says_so():
    fake = Fake(runs=[{**RUN, "conclusion": "success"}], jobs=[*FULL, _mac("success")])
    lines = promote.promote("aaaa", run=fake, release=True)
    assert fake.pushed and "7 jobs, 1 skipped, macOS included (a release)" in lines[0]
    assert promote.main(["aaaa", "--release", "--dry-run"],
                        run=Fake(runs=[{**RUN, "conclusion": "success"}], jobs=[*FULL, _mac("success")])) == 0

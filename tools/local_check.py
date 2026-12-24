#!/usr/bin/env python3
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
The local check (decision 0055 rules 3 and 4; task 0178): what CI doesn't
run because it needs OpenFOAM, in about five minutes.  From the
repository root::

    python3 tools/local_check.py              # every step
    python3 tools/local_check.py --order      # and the MMS k = 2 levels
    python3 tools/local_check.py --require    # no OpenFOAM runner is a failure
    python3 tools/local_check.py --before-push   # the check before a push (task 0256)

``--before-push`` runs steps s, l and t, then k, w, v and f on the files the
push changes, and the OpenFOAM steps only when those touch
:data:`WATCHED`.  ``tools/hooks/pre-push`` (opt-in; ``python3
tools/dev_setup.py`` turns the hooks on) runs it with the pushed files.

Steps:

s. every Python file parses at the oldest supported Python
   (``requires-python``), by ruff's version-aware syntax errors (task
   0194): syntax newer than the floor fails here, not in CI's oldest job;
l. the lint, ``ruff check`` on :data:`LINT_PATHS` with ``pyproject.toml``'s
   rules (pyflakes and bugbear; decision 0062, task 0209), as CI runs it;
t. the type check, ``mypy`` with ``pyproject.toml``'s ``[tool.mypy]``
   (the packages it lists; decision 0062, task 0211), as CI runs it;
a. the ``openfoam``-marked runner and recipe tests (what CI's OpenFOAM
   job ran);
b. the volunteer try-out end to end: ``prepare``, ``run``, ``collect``
   and ``check`` on ``poiseuille try_np2``, in a temporary directory; then
   Poiseuille's coarse level through ``python3 -m validation run``, its
   six stages compared with the stored level (task 0198);
c. every fitting: the MMS case's 16 ``<fitting>_k1`` levels, each
   compared with its stored values, in parallel;
d. every volunteer card valid, and its levels known to its driver (no
   solving);
e. every export check's coarsest level, compared with its stored values,
   when its image is on this machine (``--no-exports`` leaves them out).

With ``--before-push`` only (task 0256):

k. links: every relative link in the records and user pages the push
   changes resolves, anchors included, and no target is elided
   (``tools/md_links.py``);
w. the website: ``docs/site.py`` builds the site into the check's
   temporary folder when the push changes ``docs/site.py``,
   ``essens.yaml`` or ``docs/site/``, or adds or renames a Markdown path
   (task 0265): a new path can collide with a page's id, which only a
   real build sees.  Without Essens, or with one older than the site
   needs, it passes and says CI builds the site;
v. derived files: when a ``results.json`` or ``case.json`` changed, each
   changed ``results.json`` is the bytes ``stored.dumps`` writes, and the
   tests that regenerate the graphs, sheets, scorecard and the agent's
   validation summary pass, or the command that fixes them is named;
f. the tests for the push's tier (``tools/ci_changes.py``; the design
   answer in task 0256): a record-only push runs the record tests, a docs
   push the docs tests, a full push the whole fast suite when it changes
   :data:`CODE`, and ``tests/project`` with the docs tests when it doesn't.  Another pytest on
   the machine stops it; ``--no-suite`` leaves it out.

A missing ruff or mypy fails steps s, l and t and names the fix,
``python3 tools/dev_setup.py``; ``.venv``'s are used when this Python has
none.

The runner is ``HEXMESH_OPENFOAM`` if set, else Docker's
``opencfd/openfoam-default:2406`` when ``docker`` answers.  Without one,
the steps that need OpenFOAM say "skipped: no OpenFOAM runner".  Nothing
is written to the cases' ``results.json``.  Exit status 0 when nothing
failed.
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import importlib.util
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCKER_RUNNER = "docker:opencfd/openfoam-default:2406"
TESTS = ("tests/io_formats/test_openfoam_runner.py", "tests/io_formats/test_msh_recipe.py")
TRY = ("poiseuille", "try_np2")
#: the level step b also runs as stages, against its stored values (task 0198)
STAGED = "coarse"
#: the MMS levels of decision 0055's note of 2026-11-18: one per fitting
FITTINGS = ("straight", "bend", "miter", "spline", "reducer", "transition", "tee",
            "tee_shells", "stack_change", "wye60", "wye90", "wye60_shell", "wye90_shell",
            "duct", "duct_tap_rect", "duct_tap_round")
#: each export check's coarsest level, as its driver's options
EXPORT_ARGS = {"fenicsx_second_order": ["--levels", "1"],
               "su2_poiseuille": ["--levels", "1"],
               "nek_poiseuille": ["--levels", "curved_a1_N3"],
               "code_saturne_poiseuille": ["--levels", "1", "--mms-levels", "1"]}
#: a stored value and a new one agree within this, relative
REL_TOL = 1e-6
#: what a run records about itself, not about the mesh or the answer; and a
#: converged solve's last residual, round-off (about 1e-15) that differs run to run
NOT_COMPARED = {"environment", "name", "precision", "wall_s", "solve_s", "cores",
                "bend_wall_s", "contributed", "seconds", "peak_rss_gb",
                "last_initial_residual"}
PASS, FAIL, SKIP = "pass", "FAIL", "skipped"
#: a push touching these runs the check (the pre-push hook; decision 0055)
WATCHED = ("hexmesh/study/", "hexmesh/assembly/_output.py", "validation/")
#: what the hook passes when it can't list the pushed files: check anyway
UNKNOWN = "?"
#: the venv tools/dev_setup.py makes; its ruff and mypy serve when this Python has none
VENV = ROOT / ".venv"
#: what a missing ruff or mypy says
SETUP = "python3 tools/dev_setup.py"


def touched(files) -> list[str]:
    """The pushed *files* (repository paths, ``/``-separated) that the
    check covers; :data:`UNKNOWN` among them counts as one."""
    return [f for f in (x.strip() for x in files)
            if f == UNKNOWN or any(f == w or f.startswith(w) for w in WATCHED)]


def python_floor() -> str:
    """The oldest supported Python as ruff's target, from ``requires-python``
    (``>=3.11`` gives ``py311``)."""
    spec = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    major, minor = spec["project"]["requires-python"].removeprefix(">=").split(".")[:2]
    return f"py{major}{minor}"


def _venv_python(venv: Path = VENV) -> Path:
    return venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def _in_venv(module: str, venv: Path = VENV) -> bool:
    py = _venv_python(venv)
    return py.exists() and subprocess.run(
        [str(py), "-c", f"import importlib.util, sys; sys.exit(not importlib.util.find_spec({module!r}))"],
        capture_output=True).returncode == 0


def _tool(module: str, venv: Path = VENV) -> list[str] | None:
    """How to run *module* (``dev`` pins it): this Python's, else the
    venv's (:data:`VENV`), else ``PATH``'s."""
    if importlib.util.find_spec(module):
        return [sys.executable, "-m", module]
    if _in_venv(module, venv):
        return [str(_venv_python(venv)), "-m", module]
    return [module] if shutil.which(module) else None


def ruff_argv() -> list[str] | None:
    """How to run ruff: see :func:`_tool`."""
    return _tool("ruff")


#: what the lint covers (task 0209); CI's lint job runs the same
LINT_PATHS = ("hexmesh", "validation", "tools", "tests")


def lint_argv() -> list[str]:
    """``ruff check`` on :data:`LINT_PATHS` with ``pyproject.toml``'s rules."""
    return [*ruff_argv(), "check", "--no-cache", "--output-format", "concise", *LINT_PATHS]


def mypy_argv() -> list[str] | None:
    """How to run mypy: see :func:`_tool`."""
    return _tool("mypy")


def types_argv() -> list[str]:
    """``mypy`` with ``pyproject.toml``'s ``[tool.mypy]``: its packages and
    options, nothing on the command line (CI's typecheck job runs the same)."""
    return [*mypy_argv(), "--no-color-output"]


def syntax_errors(files: list[str]) -> tuple[int, str]:
    """Ruff's syntax errors in *files* at :func:`python_floor`: its exit
    status and report.  ``--select E902`` (a file it can't read) turns every
    lint rule off, so only syntax is checked; ``--isolated`` ignores any
    configuration."""
    argv = [*ruff_argv(), "check", "--isolated", "--no-cache", "--target-version",
            python_floor(), "--select", "E902", "--output-format", "concise", *files]
    p = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True)
    return p.returncode, (p.stdout + p.stderr).strip()


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _exe(argv: list[str]) -> list[str]:
    """*argv* with its program resolved on ``PATH`` first (task 0173)."""
    found = shutil.which(argv[0])
    return [found, *argv[1:]] if found else list(argv)


def _run(argv: list[str], log: Path, env: dict | None = None, timeout: float = 3600) -> int:
    """Run *argv* from the repository root, its output to *log*; the exit
    status (124 on a timeout)."""
    with open(log, "w", encoding="utf-8", newline="\n") as out:
        try:
            return subprocess.run(_exe(argv), cwd=ROOT, stdout=out, stderr=subprocess.STDOUT,
                                  env={**os.environ, **(env or {})}, timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            out.write(f"\nlocal_check: timed out after {timeout:.0f} s\n")
            return 124


def docker_answers() -> bool:
    if not shutil.which("docker"):
        return False
    try:
        return subprocess.run(_exe(["docker", "info"]), stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, timeout=30).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def pick_runner(env: dict | None = None, docker=None) -> str | None:
    """``HEXMESH_OPENFOAM`` if set, else Docker's OpenFOAM when ``docker``
    answers (*docker*, by default :func:`docker_answers`), else ``None``."""
    env = os.environ if env is None else env
    if env.get("HEXMESH_OPENFOAM"):
        return env["HEXMESH_OPENFOAM"]
    return DOCKER_RUNNER if (docker or docker_answers)() else None


def image_present(image: str) -> bool:
    try:
        return subprocess.run(_exe(["docker", "image", "inspect", image]),
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              timeout=60).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


# --- comparing a level with its stored values -------------------------------------------

def differences(new, old, rel: float = REL_TOL, at: str = "") -> list[str]:
    """Where *new* and *old* (a level's values) differ: floats beyond
    *rel*, anything else unequal.  Keys in :data:`NOT_COMPARED` are left
    out; a stored key the new values lack is a difference, a new key isn't
    (a driver that records more)."""
    if isinstance(new, dict) and isinstance(old, dict):
        out = []
        for k in sorted(old):
            if k in NOT_COMPARED:
                continue
            if k not in new:
                out.append(f"{at}{k}: in the stored values only")
            else:
                out += differences(new[k], old[k], rel, f"{at}{k}.")
        return out
    if isinstance(new, list) and isinstance(old, list):
        if len(new) != len(old):
            return [f"{at.rstrip('.')}: {len(new)} items, stored {len(old)}"]
        return [d for i, (a, b) in enumerate(zip(new, old))
                for d in differences(a, b, rel, f"{at}{i}.")]
    if (isinstance(new, float) or isinstance(old, float)) and \
            isinstance(new, (int, float)) and isinstance(old, (int, float)) and \
            not isinstance(new, bool) and not isinstance(old, bool):
        if math.isclose(new, old, rel_tol=rel, abs_tol=1e-300):
            return []
        return [f"{at.rstrip('.')}: {new!r}, stored {old!r} ({new / old - 1:+.1e})"
                if old else f"{at.rstrip('.')}: {new!r}, stored {old!r}"]
    return [] if new == old else [f"{at.rstrip('.')}: {new!r}, stored {old!r}"]


def compare_levels(new_file: Path, stored_file: Path, rel: float = REL_TOL,
                   root: Path = ROOT) -> list[str]:
    """Every level in *new_file* against the level of its name in
    *stored_file* (named relative to *root*): the differences, each
    prefixed by the level's name."""
    new = json.loads(new_file.read_text(encoding="utf-8"))["levels"]
    old = {lv["name"]: lv for lv in json.loads(stored_file.read_text(encoding="utf-8"))["levels"]}
    out = []
    for lv in new:
        if lv["name"] not in old:
            out.append(f"{lv['name']}: not in {stored_file.relative_to(root).as_posix()}")
        else:
            out += [f"{lv['name']}: {d}" for d in differences(lv, old[lv["name"]], rel)]
    return out or ([] if new else [f"{new_file.name}: no levels were written"])


# --- the steps ----------------------------------------------------------------------------

def step_syntax(runner: str | None, tmp: Path, args) -> tuple[str, str]:
    if ruff_argv() is None:
        return FAIL, f"ruff isn't installed: {SETUP}"
    files = subprocess.run(["git", "ls-files", "-z", "*.py"], cwd=ROOT, capture_output=True,
                           text=True, check=True).stdout.split("\0")
    files = [f for f in files if f]
    rc, report = syntax_errors(files)
    if rc == 0:
        return PASS, f"{len(files)} files parse as Python {python_floor()[2]}.{python_floor()[3:]}"
    errors = [line for line in report.splitlines() if "invalid-syntax" in line]
    return FAIL, "; ".join(errors[:3] or report.splitlines()[-3:]) + \
        (f" (and {len(errors) - 3} more)" if len(errors) > 3 else "")


def step_lint(runner: str | None, tmp: Path, args) -> tuple[str, str]:
    if ruff_argv() is None:
        return FAIL, f"ruff isn't installed: {SETUP}"
    p = subprocess.run(lint_argv(), cwd=ROOT, capture_output=True, text=True)
    if p.returncode == 0:
        return PASS, f"ruff check {' '.join(LINT_PATHS)}: no findings"
    found = [line for line in p.stdout.splitlines() if line[:1] not in ("", " ") and ": " in line
             and not line.startswith(("Found", "["))]
    return FAIL, "; ".join(found[:3] or (p.stdout + p.stderr).strip().splitlines()[-3:]) + \
        (f" (and {len(found) - 3} more)" if len(found) > 3 else "") + \
        f"; ruff check {' '.join(LINT_PATHS)} lists them"


def step_types(runner: str | None, tmp: Path, args) -> tuple[str, str]:
    if mypy_argv() is None:
        return FAIL, f"mypy isn't installed: {SETUP}"
    p = subprocess.run(types_argv(), cwd=ROOT, capture_output=True, text=True)
    if p.returncode == 0:
        return PASS, (p.stdout.strip().splitlines() or ["mypy: no issues"])[-1]
    found = [line for line in p.stdout.splitlines() if ": error: " in line]
    return FAIL, "; ".join(found[:3] or (p.stdout + p.stderr).strip().splitlines()[-3:]) + \
        (f" (and {len(found) - 3} more)" if len(found) > 3 else "") + "; mypy lists them"


def step_tests(runner: str, tmp: Path, args) -> tuple[str, str]:
    log = tmp / "a-tests.log"
    rc = _run([sys.executable, "-m", "pytest", "-q", "-n", "0", "-p", "no:cacheprovider",
               "-m", "openfoam", *TESTS], log, env={"HEXMESH_OPENFOAM": runner})
    tail = log.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-1:]
    return (PASS if rc == 0 else FAIL), (tail[0] if tail else f"exit {rc}") + \
        ("" if rc == 0 else f"; log {log}")


def step_try(runner: str, tmp: Path, args) -> tuple[str, str]:
    case, level = TRY
    d, out = tmp / "try", tmp / "try-out"
    out.mkdir()
    vol = [sys.executable, "-m", "validation.volunteer"]
    for name, argv in (("prepare", [*vol, "prepare", case, level, "--dir", str(d),
                                    "--runner", runner]),
                       ("run", [*vol, "run", str(d)]),
                       ("collect", [*vol, "collect", str(d), "--out", str(out), "--delete"]),
                       ("check", [*vol, "check", str(out / f"{case}-{level}.contrib.json")])):
        log = tmp / f"b-{name}.log"
        if _run(argv, log) != 0:
            return FAIL, f"{name} failed; log {log}"
    log = tmp / "b-stages.log"
    if _run([sys.executable, "-m", "validation", "run", case, "--level", STAGED,
             "--runner", runner, "--dir", str(tmp / "stages")], log) != 0:
        return FAIL, f"{case} {STAGED} through the stages: not reproduced; log {log}"
    return PASS, f"{case} {level}: accepted; {case} {STAGED}'s stages reproduce it"


def _mms_level(fitting: str, k: int, runner: str, tmp: Path) -> tuple[str, float, list[str] | str]:
    t = time.monotonic()
    work, new = tmp / "mms" / f"{fitting}_k{k}", tmp / "mms" / f"{fitting}_k{k}.json"
    work.mkdir(parents=True)
    log = tmp / "mms" / f"{fitting}_k{k}.log"
    rc = _run([sys.executable, "validation/mms/run.py", "--cases", fitting, "--levels", str(k),
               "--work", str(work), "--json", str(new), "--openfoam", runner], log)
    if rc != 0 or not new.exists():
        return f"{fitting}_k{k}", time.monotonic() - t, f"exit {rc}; log {log}"
    return (f"{fitting}_k{k}", time.monotonic() - t,
            compare_levels(new, ROOT / "validation/mms/results.json"))


def step_fittings(runner: str, tmp: Path, args) -> tuple[str, str]:
    jobs = [(f, k) for f in FITTINGS for k in ((1, 2) if args.order else (1,))]
    bad, times = [], {}
    with cf.ThreadPoolExecutor(args.jobs) as pool:        # each level its own process
        for name, secs, got in pool.map(lambda j: _mms_level(*j, runner, tmp), jobs):
            times[name] = secs
            if got:
                bad.append(f"{name}: {got}" if isinstance(got, str) else
                           f"{name}: {len(got)} differences, first {got[0]}")
            print(f"    {name}: {'ok' if not got else 'FAIL'} ({secs:.0f} s)", flush=True)
    args.record["fitting_s"] = times
    if bad:
        return FAIL, "; ".join(bad)
    return PASS, f"{len(jobs)} levels match their stored values (slowest " \
                 f"{max(times, key=times.get)}, {max(times.values()):.0f} s)"


def step_cards(runner: str | None, tmp: Path, args) -> tuple[str, str]:
    vol = _load("volunteer", "validation/volunteer.py")
    bad, n = [], 0
    for case, card in vol.cards().items():
        drv = vol.driver(case)
        for level in card["levels"]:
            n += 1
            try:
                drv.check_level(level)
            except ValueError as e:
                bad.append(f"{case} {level}: {e}")
    if bad:
        return FAIL, "; ".join(bad)
    return PASS, f"{len(vol.cards())} cards, {n} levels known to their drivers " \
                 "(every case's card comes with task 0179)"


def _export(name: str, tmp: Path) -> tuple[str, float, str, list[str] | str]:
    cases = _load("cases", "validation/tools/cases.py")
    d = cases.path(name)
    drv = _load(f"{name}_run", f"{cases.rel(name)}/run.py")
    if not image_present(drv.IMAGE):
        return name, 0.0, SKIP, f"image {drv.IMAGE.split('@')[0]} not on this machine"
    t = time.monotonic()
    work, new, log = tmp / "exports" / name, tmp / "exports" / f"{name}.json", \
        tmp / "exports" / f"{name}.log"
    work.mkdir(parents=True)
    rc = _run([sys.executable, f"{cases.rel(name)}/run.py", *EXPORT_ARGS.get(name, []),
               "--work", str(work), "--json", str(new)], log)
    if rc != 0 or not new.exists():
        return name, time.monotonic() - t, FAIL, f"exit {rc}; log {log}"
    got = compare_levels(new, d / "results.json")
    return name, time.monotonic() - t, (FAIL if got else PASS), got


def step_exports(runner: str | None, tmp: Path, args) -> tuple[str, str]:
    cases = _load("cases", "validation/tools/cases.py")
    names = cases.names("export")
    if not docker_answers():
        return SKIP, "Docker doesn't answer"
    parts, status = [], PASS
    with cf.ThreadPoolExecutor(len(names) or 1) as pool:
        for name, secs, st, got in pool.map(lambda n: _export(n, tmp), names):
            args.record.setdefault("export_s", {})[name] = secs
            if st == FAIL:
                status = FAIL
                parts.append(f"{name}: " + (got if isinstance(got, str) else
                                            f"{len(got)} differences, first {got[0]}"))
            else:
                parts.append(f"{name}: {'ok' if st == PASS else got} ({secs:.0f} s)")
            print(f"    {name}: {st} ({secs:.0f} s)", flush=True)
    if status == PASS and all("not on this machine" in p for p in parts):
        status = SKIP
    return status, "; ".join(parts)


# --- the steps before a push (task 0256) ---------------------------------------------------

#: the tests that regenerate what a results.json or case.json feeds, and the
#: command that fixes each when it fails
DERIVED = (
    ("tests/validation_suite/test_validation_meta.py::test_every_graph_is_current_small_and_embedded",
     "python3 -m validation.tools.plots <case>"),
    ("tests/validation_suite/test_validation_sheet.py", "python3 -m validation.tools.sheet"),
    ("tests/agent/test_agent_manifest.py::test_the_validation_summary_matches_the_cases",
     "python3 -m validation.tools.summary"),
)


def pushed(files) -> list[str]:
    """The pushed paths, without blanks and repeats, in order."""
    return list(dict.fromkeys(f.strip() for f in files if f.strip()))


def branch_files(base: str = "origin/next") -> list[str]:
    """What ``HEAD`` changes since its merge base with *base*: the files a
    push of it to ``next`` sends; :data:`UNKNOWN` when git can't say."""
    try:
        mb = subprocess.run(["git", "merge-base", base, "HEAD"], cwd=ROOT, capture_output=True,
                            text=True, check=True).stdout.strip()
        out = subprocess.run(["git", "diff", "--name-only", mb, "HEAD"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return [UNKNOWN]
    return pushed(out.splitlines())


def new_paths(base: str = "origin/next") -> list[str] | None:
    """The paths ``HEAD`` adds since its merge base with *base*, a rename's
    new name included; None when git can't say."""
    try:
        mb = subprocess.run(["git", "merge-base", base, "HEAD"], cwd=ROOT, capture_output=True,
                            text=True, check=True).stdout.strip()
        out = subprocess.run(["git", "diff", "--name-status", "--no-renames", mb, "HEAD"],
                             cwd=ROOT, capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    return [line.split("\t")[-1] for line in out.splitlines() if line.startswith("A")]


#: what the site's build reads besides the pages (task 0265)
SITE_INPUTS = ("docs/site.py", "essens.yaml")
SITE_DIR = "docs/site/"


def site_reasons(files, new: list[str] | None) -> list[str]:
    """The pushed files that can break the site's build: its inputs, and
    the Markdown paths the push adds (every ``.md`` when *new* is None,
    as with ``--files-from``, which gives names only)."""
    return [f for f in files if f in SITE_INPUTS or f.startswith(SITE_DIR)
            or (f.endswith(".md") and (new is None or f in new))]


def essens_says() -> str | None:
    """What ``essens --version`` prints, or None when it isn't on ``PATH``."""
    exe = shutil.which("essens")
    if exe is None:
        return None
    r = subprocess.run([exe, "--version"], capture_output=True, text=True)
    return (r.stdout or r.stderr).strip()


def build_error(log: Path) -> str:
    """The site build's message: its last ``site:`` line, and the line after
    it when that one ends with a colon (``essens lint failed:``)."""
    lines = [x for x in log.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()]
    at = max((i for i, x in enumerate(lines) if x.startswith("site:")), default=None)
    if at is None:
        return lines[-1][:300] if lines else "no output"
    said = lines[at]
    if said.endswith(":") and at + 1 < len(lines):
        said += " " + lines[at + 1].strip()
    return said[:300]


def step_site(runner: str | None, tmp: Path, args) -> tuple[str, str]:
    why = site_reasons(args.files, args.new)
    if not why:
        return PASS, "not needed: the push changes no site input and adds no Markdown path"
    named = why[0] + (f" and {len(why) - 1} more" if len(why) > 1 else "")
    if args.new is None and any(f.endswith(".md") for f in why):
        named += " (--files-from gives names only: every .md counted as new)"
    reported = essens_says()
    if reported is None:
        return PASS, f"not run for {named}: Essens isn't installed (CI builds the site)"
    site = _load("hexmesh_docs_site", "docs/site.py")
    if site.need_version(reported):
        want = ".".join(map(str, site.ESSENS_VERSION))
        return PASS, (f"not run for {named}: {reported or 'this Essens'} is older than the "
                      f"{want} the site needs (CI builds the site)")
    out, log = tmp / "w-site", tmp / "w-site.log"
    rc = _run([sys.executable, "docs/site.py", "--out", str(out)], log, timeout=1800)
    shutil.rmtree(out, ignore_errors=True)                # disk is short: the log stays
    if rc != 0:
        return FAIL, f"for {named}: {build_error(log)}; log {log}"
    pages = next((x for x in log.read_text(encoding="utf-8").splitlines()
                  if x.startswith("site:") and " pages" in x), "built")
    return PASS, f"for {named}: {pages.removeprefix('site: ')}"


def page_files(files, root: Path = ROOT) -> list[Path]:
    """The records and user pages among *files* (``tools/ci_changes.py``'s
    lists) that are Markdown and still exist."""
    cc = _load("ci_changes", "tools/ci_changes.py")
    return [root / f for f in files if f.endswith(".md") and (root / f).is_file()
            and (cc.is_record(f) or cc.is_user_page(f))]


def link_problems(files, root: Path = ROOT) -> list[str]:
    md = _load("md_links", "tools/md_links.py")
    return [f"{p.relative_to(root).as_posix()}: {b}" for p in page_files(files, root)
            for b in md.broken(p, root)]


def step_links(runner: str | None, tmp: Path, args) -> tuple[str, str]:
    pages = page_files(args.files)
    if not pages:
        return PASS, "not needed: the push changes no record or user page"
    bad = link_problems(args.files)
    if bad:
        return FAIL, "; ".join(bad[:5]) + (f" (and {len(bad) - 5} more)" if len(bad) > 5 else "")
    return PASS, f"{len(pages)} changed records and pages: every relative link resolves"


def results_files(files) -> list[str]:
    """The ``results.json`` and ``case.json`` files among *files*."""
    return [f for f in files if f.startswith("validation/")
            and f.rsplit("/", 1)[-1] in ("results.json", "case.json")]


def hand_written(files, root: Path = ROOT) -> list[str]:
    """The changed ``results.json`` files that aren't the bytes
    ``stored.dumps`` writes (a hand ``json.dump`` failed every CI job,
    2026-12-02)."""
    stored = _load("stored", "validation/tools/results.py")
    bad = []
    for f in results_files(files):
        path = root / f
        if f.endswith("results.json") and path.is_file():
            raw = path.read_text(encoding="utf-8")
            try:
                same = stored.dumps(json.loads(raw)) == raw
            except ValueError as e:
                bad.append(f"{f}: not JSON ({e})")
                continue
            if not same:
                bad.append(f"{f}: not as stored.dumps writes it; write it with "
                           "validation/tools/results.py's write() or dumps()")
    return bad


def step_derived(runner: str | None, tmp: Path, args) -> tuple[str, str]:
    changed = results_files(args.files)
    if not changed and UNKNOWN not in args.files:
        return PASS, "not needed: no results.json or case.json changed"
    bad = hand_written(args.files)
    log = tmp / "v-derived.log"
    rc = _run([sys.executable, "-m", "pytest", "-q", "-n", "0", "-p", "no:cacheprovider", "-rf",
               *(t for t, _ in DERIVED)], log)
    if rc != 0:
        text = log.read_text(encoding="utf-8", errors="replace")
        for test, fix in DERIVED:
            if f"FAILED {test}" in text:
                bad.append(f"{test.rsplit('/', 1)[-1]} fails: {fix}")
        if not any("fails:" in b for b in bad):
            bad.append(f"the derived-file tests failed; log {log}")
    if bad:
        return FAIL, "; ".join(bad)
    return PASS, f"{len(changed) or 'unknown'} changed: stored as dumps writes them; " \
                 "graphs, sheets and the agent's summary current"


def other_pytest(me: int | None = None) -> list[str]:
    """Other pytest runs on this machine (``pgrep -af pytest``), not this
    process or its parents: CLAUDE.md asks to check before a long run."""
    if not shutil.which("pgrep"):
        return []
    mine = {me or os.getpid(), os.getppid()}
    out = subprocess.run(["pgrep", "-af", "pytest"], capture_output=True, text=True).stdout
    return [line for line in out.splitlines()
            if line.split(maxsplit=1)[0].isdigit() and int(line.split(maxsplit=1)[0]) not in mine
            and "pgrep" not in line]


#: a full push touching these runs the whole fast suite; one that touches
#: none (workflows, tools, pyproject.toml) runs tests/project (task 0256,
#: the design answer of 2026-12-23)
CODE = ("hexmesh/", "validation/", "tests/")


def suite_tests(files) -> tuple[str, list[str]]:
    """Which tests step f runs for the pushed *files*, by
    ``tools/ci_changes.py``'s tier: what it is, and pytest's paths (none:
    the whole fast suite)."""
    cc = _load("ci_changes", "tools/ci_changes.py")
    if UNKNOWN in files or not files:
        return "the fast suite (the pushed files unknown)", []
    kind = cc.classify([("M", f) for f in files])
    if kind == cc.RECORD_ONLY:
        return "the record tests (a record-only push)", list(cc.RECORD_TESTS)
    if kind == cc.DOCS:
        return "the docs tests (a docs push)", list(cc.DOCS_TESTS)
    if not any(f.startswith(CODE) for f in files):
        rest = [t for t in cc.DOCS_TESTS if not t.startswith("tests/project/")]
        return "tests/project and the docs tests (no file under " + ", ".join(CODE) + ")", \
            ["tests/project", *rest]
    return "the fast suite", []


def step_suite(runner: str | None, tmp: Path, args) -> tuple[str, str]:
    busy = other_pytest()
    if busy:
        return FAIL, f"another pytest is running ({busy[0][:120]}" + \
            (f", and {len(busy) - 1} more" if len(busy) > 1 else "") + \
            "): wait for it, then run the check again"
    what, tests = suite_tests(args.files)
    log = tmp / "f-suite.log"
    rc = _run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rfE", *tests],
              log, timeout=2 * 3600)
    text = log.read_text(encoding="utf-8", errors="replace").strip().splitlines()
    tail = text[-1] if text else f"exit {rc}"
    if rc == 0:
        return PASS, f"{what}: {tail}"
    failed = [line.removeprefix("FAILED ").removeprefix("ERROR ").split(" - ")[0]
              for line in text if line.startswith(("FAILED ", "ERROR "))]
    return FAIL, f"{what}: {tail}" + (f"; first {failed[0]}" if failed else "") + f"; log {log}"


STEPS = (("s", "syntax at the Python floor", step_syntax, False),
         ("l", "lint (ruff: pyflakes, bugbear)", step_lint, False),
         ("t", "type check (mypy)", step_types, False),
         ("k", "links in changed records and pages", step_links, False),
         ("w", "the website, when the push can break it", step_site, False),
         ("v", "derived files of changed results", step_derived, False),
         ("f", "the fast suite", step_suite, False),
         ("a", "OpenFOAM runner and recipe tests", step_tests, True),
         ("b", "volunteer try-out end to end", step_try, True),
         ("c", "every fitting (MMS k = 1)", step_fittings, True),
         ("d", "volunteer cards and levels", step_cards, False),
         ("e", "export checks, coarsest level", step_exports, False))


def main(argv=None) -> int:
    from hexmesh.study.openfoam import physical_cores
    ap = argparse.ArgumentParser(description=__doc__.strip().split("\n\n")[0].strip(),
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--order", action="store_true",
                    help="also the MMS k = 2 levels, which give an order of convergence")
    ap.add_argument("--require", action="store_true",
                    help="fail, rather than skip, when there is no OpenFOAM runner")
    ap.add_argument("--no-exports", action="store_true", help="leave out step e")
    ap.add_argument("--steps", default="sltabcde",
                    help="the steps to run (default %(default)s; k, w, v and f need the "
                         "pushed files, from --before-push)")
    ap.add_argument("--jobs", type=int, default=physical_cores(),
                    help="levels run at once in step c (default: the physical cores, "
                         "%(default)s); check for other runs first")
    ap.add_argument("--keep", action="store_true", help="keep the temporary directory")
    ap.add_argument("--if-touched", action="store_true",
                    help="read the pushed files from stdin, one per line (the pre-push "
                         "hook), and run only if one is under " + ", ".join(WATCHED)
                         + "; steps s, l and t alone if only other Python files are")
    ap.add_argument("--before-push", action="store_true",
                    help="the check before a push: s, l, t, then k, w, v and f on the pushed "
                         "files, and the OpenFOAM steps if those touch " + ", ".join(WATCHED))
    ap.add_argument("--files-from", metavar="FILE",
                    help="with --before-push: the pushed files, one per line ('-': stdin, "
                         "as the pre-push hook gives them); default: what HEAD changes "
                         "since its merge base with origin/next")
    ap.add_argument("--no-suite", action="store_true", help="with --before-push: leave out step f")
    args = ap.parse_args(argv)
    args.record = {}
    args.files = []
    args.new = None
    if args.before_push:
        if args.files_from:
            with (sys.stdin if args.files_from == "-" else
                  open(args.files_from, encoding="utf-8")) as f:
                args.files = pushed(f.read().splitlines())
        else:
            args.files = branch_files()
            args.new = new_paths()
        hits = touched(args.files)
        args.steps = "sltkwv" + ("" if args.no_suite else "f") + ("abcde" if hits else "")
        print(f"before push: {len(args.files)} changed files"
              + (f"; OpenFOAM steps for {hits[0]}" if hits else "; no OpenFOAM steps"),
              flush=True)
    elif args.if_touched:
        listed = [f.strip() for f in sys.stdin.read().splitlines()]
        hits = touched(listed)
        python = [f for f in listed if f.endswith(".py")]
        if not hits and not python:
            print("local check: not needed (the push changes nothing under "
                  f"{', '.join(WATCHED)}, and no Python file)")
            return 0
        if not hits:
            print(f"local check: the push changes {python[0]}"
                  + (f" and {len(python) - 1} more" if len(python) > 1 else "")
                  + "; steps s, l and t only", flush=True)
            args.steps = "slt"
        else:
            print(f"local check: the push changes {hits[0]}"
                  + (f" and {len(hits) - 1} more" if len(hits) > 1 else ""), flush=True)
    runner = pick_runner()
    import numpy
    print(f"NumPy {numpy.__version__}", flush=True)
    if int(numpy.__version__.split(".")[0]) < 2:          # task 0196: users get 2.x from pip
        print("  warning: NumPy 1; pip gives users 2, so its faults won't show here: run this "
              "from a venv made with pip install -e \".[dev,study]\"", flush=True)
    print(f"OpenFOAM runner: {runner or 'none (set HEXMESH_OPENFOAM, or start Docker)'}",
          flush=True)
    tmp = Path(tempfile.mkdtemp(prefix="hexmesh-local-check-"))
    rows, t0 = [], time.monotonic()
    for key, title, step, needs_openfoam in STEPS:
        if key not in args.steps or (key == "e" and args.no_exports):
            continue
        print(f"{key}. {title} ...", flush=True)
        t = time.monotonic()
        if needs_openfoam and runner is None:
            status, detail = (FAIL if args.require else SKIP), "no OpenFOAM runner"
        else:
            try:
                status, detail = step(runner, tmp, args)
            except Exception as e:                       # the next step still runs
                status, detail = FAIL, f"{type(e).__name__}: {e}"
        rows.append((key, title, status, time.monotonic() - t, detail))
        print(f"   {status}: {detail} ({rows[-1][3]:.0f} s)", flush=True)
    total = time.monotonic() - t0
    print("\nlocal check:")
    for key, title, status, secs, _detail in rows:
        print(f"  {status:7} {key}. {title} ({secs:.0f} s)")
    failed = [r for r in rows if r[2] == FAIL]
    print(f"  total {total:.0f} s: {'FAILED' if failed else 'passed'}"
          + (f" ({len([r for r in rows if r[2] == SKIP])} skipped)"
             if any(r[2] == SKIP for r in rows) else ""))
    if args.record:
        (tmp / "times.json").write_text(json.dumps(args.record, indent=1), encoding="utf-8", newline="\n")
    if (failed or args.keep) and any(tmp.iterdir()):     # nothing to keep: no step wrote a log
        print(f"  logs kept in {tmp}")
    else:
        shutil.rmtree(tmp, ignore_errors=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    sys.exit(main())

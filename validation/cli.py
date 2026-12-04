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
The validation command (decision 0061, task 0203): one front door to the
validation cases, in a checkout.  From the repository root::

    python3 -m validation                      # where to start
    python3 -m validation doctor               # is this machine ready to run a case?
    python3 -m validation list [--open]        # every case; --open: levels open to volunteers
    python3 -m validation show <case>          # a case's sheet
    python3 -m validation run <case> [--level L] [--np N] [--contribute]
    python3 -m validation run <case> --level L [--stage S | --from S --to S] [--store]
    python3 -m validation check <file>         # a contribution, as the maintainers check it
    python3 -m validation dev <tool> …         # docs, recheck, plots, summary, local-check

(``py -m validation`` on Windows.)  A case has levels; each runs here, as
a try-out, or is open to volunteers.  Every case can be run here: ``run``
takes its quickest level by default, resumes when rerun, and ends with the
verdict.

Output is Markdown for people (``hexmesh.agent.output``); ``--json`` (or
``HEXMESH_OUTPUT=json``) gives the envelope ``{version, command, ok,
result}`` instead.  Exit 0 when ok, 1 for a failed check or input, 2 when
the machine isn't ready, 130 when stopped.
"""

from __future__ import annotations

import argparse
import contextlib
import difflib
import importlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import traceback
from pathlib import Path

from hexmesh import __version__
from hexmesh.agent import output as out

from . import volunteer as vol

ROOT = Path(__file__).resolve().parents[1]
VALIDATION = ROOT / "validation"
PROG = "py -m validation" if os.name == "nt" else "python3 -m validation"
OTHER = "python3 -m validation" if os.name == "nt" else "py -m validation"
EXIT_OK, EXIT_INVALID, EXIT_NOT_READY, EXIT_STOPPED = 0, 1, 2, 130
DEV = {"docs": "regenerate validation/VOLUNTEERS.md",
       "recheck": "recompute every case's gates from its stored results",
       "plots": "redraw the cases' figures",
       "summary": "regenerate the validation summary the manifest reports",
       "local-check": "the maintainers' local check (OpenFOAM tests, try-out, coarsest levels)"}


class CliError(Exception):
    """A person's mistake: one line, its fix, the command to run."""

    def __init__(self, message: str, fix: str | None = None, command: str | None = None):
        super().__init__(message)
        self.fix, self.command = fix, command


def cases_module():
    return vol._load("cases", VALIDATION / "tools" / "cases.py")


def _json(path: Path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


# --- what the cases hold ----------------------------------------------------

def _level_name(lv: dict, i: int) -> str:
    for key in ("name", "level", "case"):
        if isinstance(lv.get(key), str):
            return lv[key]
    if lv.get("k") is not None:
        return f"k{lv['k']}"
    return f"#{i + 1}"


def _hours(h: float | None) -> str:
    if h is None:
        return "not measured"
    if h < 1 / 60:
        return f"{h * 3600:.0f} s"
    if h < 1:
        return f"{h * 60:.0f} min"
    return f"{h:.1f} h"


def _req_hours(req: dict) -> str:
    return ("~" if req.get("basis") == "estimated" else "") + _hours(req["value"])


def _machine_credit(given: dict | None) -> str | None:
    """A contributed level's machine for its credit: the contributor's
    label (``--machine``), else the short form of the first recorded
    machine (task 0175), else ``None``."""
    if not given:
        return None
    if given.get("machine"):
        return given["machine"]
    records = given.get("machine_record") or []
    return vol.machine_module().short(records[0]) if records else None


def levels(name: str, path: Path) -> list[dict]:
    """Every level of a case, with where it runs: ``{name, cells, state,
    by, date, hours, basis, offered}``.  ``state`` is ``here`` (run and
    stored by the maintainers), ``contributed`` (by a named volunteer),
    ``try-out`` or ``open`` (offered to volunteers, not run yet)."""
    out_, seen = [], set()
    data = _json(path / "results.json") or {"levels": []}
    for i, lv in enumerate(data.get("levels", [])):
        lname = _level_name(lv, i)
        env = lv.get("environment") or {}
        given = env.get("contributed")
        wall = lv.get("wall_s")
        out_.append({"name": lname, "cells": lv.get("cells") if isinstance(lv.get("cells"), int)
                     else None,
                     "state": "contributed" if given else "here",
                     "by": (given or {}).get("name"), "on": _machine_credit(given),
                     "date": env.get("date"),
                     "hours": wall / 3600 if isinstance(wall, (int, float)) else None,
                     "basis": "measured" if isinstance(wall, (int, float)) else None,
                     "offered": False})
        seen.add(lname)
    card = vol.cards().get(name)
    for lname, lv in (card or {}).get("levels", {}).items():
        req = lv["requirements"]
        row = {"name": lname, "cells": req.get("cells", {}).get("value"),
               "state": "try-out" if lv.get("try") else "open", "by": None, "on": None,
               "date": None,
               "hours": req["wall_time"]["value"], "basis": req["wall_time"]["basis"],
               "offered": True, "requirements": req}
        if lname in seen:                                   # stored and still offered
            old = next(r for r in out_ if r["name"] == lname)
            old.update(offered=True, requirements=req)
            if old["hours"] is None:
                old.update(hours=row["hours"], basis=row["basis"])
            continue
        out_.append(row)
    return out_


def case_info(name: str, path: Path) -> dict:
    meta = _json(path / "case.json") or {}
    lv = levels(name, path)
    runnable = [r for r in lv if r["offered"]]
    cheapest = min(runnable, key=lambda r: r["hours"] if r["hours"] is not None else 1e9,
                   default=None)
    return {"case": name, "kind": meta.get("kind", "validation"),
            "title": meta.get("title", name), "headline": meta.get("headline"),
            "verdict": meta.get("status", "no case.json"), "category": meta.get("category"),
            "gates": meta.get("gates", []), "checks": meta.get("checks", []),
            "lessons": meta.get("lessons", []), "levels": lv,
            "cheapest": cheapest and cheapest["name"],
            "rel": path.relative_to(ROOT).as_posix()}


def all_cases() -> dict[str, dict]:
    return {n: case_info(n, p) for n, p in cases_module().found(ROOT).items()}


def _case(name: str) -> dict:
    found = cases_module().found(ROOT)
    if name not in found:
        raise CliError(_unknown("case", name, sorted(found)), f"`{PROG} list` shows them",
                       f"{PROG} list")
    return case_info(name, found[name])


def _unknown(what: str, name: str, options: list[str]) -> str:
    near = difflib.get_close_matches(name, options, n=1)
    return f"no {what} {name!r}" + (f"; did you mean {near[0]!r}?" if near else "")


def _size(req: dict) -> str:
    """A memory or disk requirement in a readable unit; ``~`` an estimate."""
    v, unit = req["value"], req.get("unit", "GB")
    text = f"{v * 1000:.0f} MB" if unit == "GB" and v < 0.1 else f"{v:g} {unit}"
    return ("~" if req.get("basis") == "estimated" else "") + text


def _state_word(r: dict) -> str:
    if r["state"] == "contributed":
        return f"contributed by {r['by'] or 'a volunteer'}" + (
            f" ({str(r['date'])[:10]})" if r["date"] else "") + (
            f", on {r['on']}" if r.get("on") else "")
    return {"here": "stored", "try-out": "try-out", "open": "open to volunteers"}[r["state"]]


def _levels_word(lv: list[dict]) -> str:
    counts = {}
    for r in lv:
        key = "contributed" if r["state"] == "contributed" else r["state"]
        counts[key] = counts.get(key, 0) + 1
    words = {"here": "stored", "contributed": "contributed", "try-out": "try-out",
             "open": "open"}
    return ", ".join(f"{n} {words[k]}" for k, n in counts.items()) or "none stored"


# --- doctor -----------------------------------------------------------------

def _check(name, status, detail, fix=None, required=True) -> dict:
    """*status*: ``ok``, ``warn`` or ``fail``."""
    return {"name": name, "status": status, "ok": status != "fail", "required": required,
            "detail": detail, "fix": None if status == "ok" else fix}


def _run(argv, timeout=30) -> tuple[int, str]:
    try:
        p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        return 127, "not found"
    except subprocess.TimeoutExpired:
        return 124, f"no answer in {timeout} s"
    return p.returncode, (p.stderr or p.stdout).strip()


def _try_card() -> dict:
    return next((c for c in vol.cards().values()
                 if any(lv.get("try") for lv in c["levels"].values())),
                next(iter(vol.cards().values())))


def _version_of(spec: str) -> str:
    """The OpenFOAM version runner *spec* reports ("" when none)."""
    from hexmesh.study import openfoam as of
    of.set_runner(spec)
    return of.require_version("any", allow_other=True)


def _docker_checks(image: str, run) -> list[dict]:
    code, text = run(["docker", "info", "--format", "{{.ServerVersion}}"])
    if code != 0:
        if "permission denied" in text.lower():
            return [_check("Docker", "fail", "installed, but this user can't reach it",
                           "add yourself to the docker group (`sudo usermod -aG docker $USER`) "
                           "and log in again")]
        return [_check("Docker", "fail", "installed, but not running",
                       "start Docker Desktop (Windows, macOS) or `sudo systemctl start docker` "
                       "(Linux), then run doctor again")]
    checks = [_check("Docker", "ok", f"running (server {text.splitlines()[-1] if text else '?'})")]
    code, _ = run(["docker", "image", "inspect", image])
    checks.append(_check("OpenFOAM image", "ok" if code == 0 else "warn",
                         f"`{image}`" + (" present" if code == 0 else
                                         " not downloaded yet: the first run pulls it "
                                         "(about 1 GB)"),
                         f"`docker pull {image}` now, or let the first run do it",
                         required=False))
    return checks


def runner_checks(which=shutil.which, run=_run, version_of=_version_of) -> list[dict]:
    """How OpenFOAM would run the try-out here: the runner ``run`` picks
    (on PATH, native, Apptainer, Docker), and whether its version is the
    card's; when it isn't, Docker with the card's image instead."""
    c = _try_card()
    want, image = c["openfoam"]["version"], c["openfoam"]["image"]
    try:
        spec = vol.pick_runner(c, None)
    except vol.VolunteerError:
        return [_check("OpenFOAM runner", "fail", "no OpenFOAM, Apptainer or Docker found",
                       "install Docker (https://docs.docker.com/get-docker/) and start it; or "
                       "load OpenFOAM (`module load …`) or set HEXMESH_OPENFOAM_RC to its "
                       "bashrc")]
    if spec.startswith("docker:"):
        return _docker_checks(image, run)
    if spec.startswith("apptainer:"):
        return [_check("OpenFOAM runner", "ok", "Apptainer (pulls the card's image when run)")]
    from hexmesh.study import openfoam as of
    got = version_of(spec)
    where = f"`{spec}`"
    if spec == "path":
        where = f"OpenFOAM on PATH (`{which('gmshToFoam')}`)"
        if not got and of.OPENFOAM_RC.exists():     # a distro package: no version in its env
            got = version_of("native")
    if got.lstrip("vV") == want.lstrip("vV"):
        return [_check("OpenFOAM runner", "ok", f"{where}: OpenFOAM {got}")]
    found = f"{where} is OpenFOAM {got or '(version unknown)'}, but the cases need {want}"
    if which("docker"):
        docker = _docker_checks(image, run)
        if docker[0]["ok"]:
            return [_check("OpenFOAM runner", "ok", f"{found}: `run` uses Docker")] + docker
        return [_check("OpenFOAM runner", "fail", found, docker[0]["fix"])] + docker[1:]
    return [_check("OpenFOAM runner", "fail", found,
                   f"install Docker, or load OpenFOAM {want}")]


def resolve_runner(c: dict, given: str | None) -> str:
    """The runner ``run`` uses: *given*, else the one found; when the found
    one has another OpenFOAM version, Docker with the card's image."""
    from hexmesh.study.definition import StudyError
    spec = vol.pick_runner(c, given)
    try:
        vol.use_runner(spec, c["openfoam"]["version"], False)
        return spec
    except StudyError as e:
        alt = f"docker:{c['openfoam']['image']}"
        if given or spec == alt or not shutil.which("docker"):
            raise
        out.progress(f"{e}; using {alt}")
        return alt


def _gmsh() -> dict:
    from hexmesh.agent import cli as hcli
    version, error = hcli._gmsh_probe()
    if version is None:
        return _check("gmsh", "fail", f"not importable ({error})",
                      "`pip install gmsh` (on Linux also libglu1-mesa, libxrender1, "
                      "libxcursor1, libxft2 and libxinerama1)")
    return _check("gmsh", "ok", version)


def doctor(*, numpy_version=None, gmsh=None, runner=None, free_gb=None, cores=None,
           synced=False) -> list[dict]:
    """Is this machine ready to run the cheapest level?  The keywords stand
    in for what is measured here (tests)."""
    import numpy
    py = sys.version_info
    checks = [_check("Python", "ok" if py[:2] >= (3, 11) else "fail",
                     f"{py.major}.{py.minor}.{py.micro}", "install Python 3.11 or newer")]
    nv = numpy_version or numpy.__version__
    checks.append(_check(
        "NumPy", "ok" if int(nv.split(".")[0]) >= 2 else "warn",
        nv + ("" if int(nv.split(".")[0]) >= 2 else
              ": pip gives volunteers NumPy 2, so a run here may differ from theirs"),
        "`pip install \"numpy>=2\"` in a venv, so this machine runs what a volunteer runs",
        required=False))
    checks.append(gmsh or _gmsh())
    checks.append(_check("jsonschema", "ok" if importlib.util.find_spec("jsonschema") else "fail",
                         "found" if importlib.util.find_spec("jsonschema") else
                         "not installed: `check` needs it",
                         "`pip install jsonschema`"))
    checks += runner if runner is not None else runner_checks()
    need = max((r["requirements"]["peak_disk"]["value"] for c in vol.cards().values()
                for r in [{"requirements": lv["requirements"]} for lv in c["levels"].values()
                          if lv.get("try")]), default=1.0)
    free = free_gb if free_gb is not None else shutil.disk_usage(Path.cwd()).free / 1e9
    checks.append(_check("free disk", "ok" if free >= need else "fail",
                         f"{free:.1f} GB here (the try-out needs about "
                         f"{_size({'value': need, 'unit': 'GB'})})",
                         "free some space, or run from a directory on another disk"))
    house = vol.housekeeping()
    synced = house.synced_folder(Path.cwd()) if synced is False else synced
    checks.append(_check("run folder", "warn" if synced else "ok",
                         f"here is inside {synced}" if synced else
                         "not in a synced folder (OneDrive, Dropbox, iCloud, Google Drive)",
                         house.synced_warning(synced) if synced else None, required=False))
    if cores is None:
        from hexmesh.study.openfoam import physical_cores
        cores = physical_cores()
    checks.append(_check("physical cores", "ok", f"{cores}: `run` uses up to the level's "
                                                 "cores, capped here", required=False))
    return checks


# --- the commands -----------------------------------------------------------

def cmd_start(args) -> tuple[bool, dict, out.Doc]:
    doc = out.Doc().h("hexmesh validation", 1)
    doc.p("The validation cases: each asks whether hexmesh's meshes give the right answer "
          "for a flow with a known one, and says how close.  A case has levels; each runs "
          "here, as a try-out on your machine, or is open to volunteers with more cores.")
    doc.h("Try it", 2)
    doc.table(["step", "command", "does"],
              [[1, out.code(f"{PROG} doctor"), "check this machine can run a case"],
               [2, out.code(f"{PROG} list"), "every case, its verdict and levels"],
               [3, out.code(f"{PROG} run poiseuille"), "the try-out: a few minutes, with Docker"]],
              align="rll")
    doc.h("Commands", 2)
    doc.table(["command", "does"], [
        [out.code("doctor"), "Python, NumPy, gmsh, the OpenFOAM runner, disk, cores"],
        [out.code("list [--open]"), "every case; `--open`: the levels open to volunteers"],
        [out.code("show <case>"), "a case's sheet: verdict, gates, levels, the commands"],
        [out.code("run <case>"), "run it on your machine: its quickest level (`--level`, "
                                 "`--np`, `--contribute`; `--stage` for one step)"],
        [out.code("check <file>"), "check a contribution, as the maintainers will"],
        [out.code("dev …"), "the maintainers' tools"]])
    doc.p(f"Help on one: `{PROG} <command> --help`.  On Windows: `py -m validation`.")
    doc.next([(f"{PROG} doctor", "start here"), (f"{PROG} list", "see the cases")])
    return True, {"commands": ["doctor", "list", "show", "run", "check", "dev"]}, doc


def cmd_doctor(args) -> tuple[bool, dict, out.Doc]:
    checks = doctor()
    ok = all(c["ok"] for c in checks if c["required"])
    doc = out.Doc().h("validation doctor", 2)
    doc.table(["check", "status", "detail"],
              [[c["name"], {"ok": "ok", "warn": "warn", "fail": "FAIL"}[c["status"]],
                c["detail"]] for c in checks])
    fixes = [f"**{c['name']}**: {c['fix']}" for c in checks if c["fix"]]
    if fixes:
        doc.h("To fix", 3).bullets(fixes)
    if ok:
        doc.p("Ready to run the try-out.")
        doc.next([(f"{PROG} run poiseuille", "the try-out, a few minutes"),
                  (f"{PROG} list", "every case")])
    else:
        doc.p("Not ready: fix the FAIL rows.")
        doc.next([(f"{PROG} doctor", "after the fixes, check again")])
    return ok, {"ok": ok, "checks": checks}, doc


# --- what anyone can run ----------------------------------------------------
# Every case invites a run: ``run <case> --level <level>`` works for a level
# offered to volunteers, a level of a case on the stage interface, and a level
# the case's own driver can name back (the tee, until task 0213), which
# ``run`` launches itself.  ``run <case>`` takes the quickest of them.

def _how(c: dict) -> dict[str, str]:
    """Each runnable level of case *c*: ``offered``, ``stages`` or ``driver``."""
    how = {r["name"]: "offered" for r in c["levels"] if r["offered"]}
    for name in _stage_levels(c["case"]):
        how.setdefault(name, "stages")
    if not how:
        try:
            drv = vol.driver(c["case"])
        except FileNotFoundError:
            drv = None
        if drv is not None and hasattr(drv, "level_argv"):
            for r in c["levels"]:
                if drv.level_argv(r["name"]) is not None:
                    how[r["name"]] = "driver"
    return how


def _quickest(c: dict) -> dict | None:
    """The quickest runnable level of *c*: a try-out first, then the fewest
    cells (many stored levels record no wall time; within a case, cells
    order the times), then the shortest time.  None when nothing runs."""
    how = _how(c)
    rows = [r for r in c["levels"] if r["name"] in how]
    if not rows:
        return None
    return min(rows, key=lambda r: (r["state"] != "try-out", r["cells"] or 1e15,
                                    r["hours"] or 0.0))


def _try_cell(c: dict) -> str:
    q = _quickest(c)
    if q is None:
        return "—"
    t = f" ({_hours(q['hours'])})" if q["hours"] is not None else ""
    return out.code(f"{PROG} run {c['case']} --level {q['name']}") + t


def cmd_list(args) -> tuple[bool, dict, out.Doc]:
    cases = all_cases()
    doc = out.Doc()
    if args.open:
        rows = sorted(((n, r) for n, c in cases.items() for r in c["levels"]
                       if r["state"] in ("open", "try-out")),
                      key=lambda x: (x[1]["hours"] or 1e9, x[0]))
        doc.h("Levels open to volunteers", 2)
        doc.p("Cheapest first; `~` marks an estimate.  A try-out validates nothing: it checks "
              "your setup before a long run.")
        doc.table(["case", "level", "cores", "wall time", "memory", "disk", "run it"],
                  [[n, r["name"] + (" (try-out)" if r["state"] == "try-out" else ""),
                    vol._short(r["requirements"]["cores"]), _req_hours(r["requirements"]["wall_time"]),
                    _size(r["requirements"]["peak_memory"]),
                    _size(r["requirements"]["peak_disk"]),
                    out.code(f"{PROG} run {n} --level {r['name']}")] for n, r in rows])
        real = next((x for x in rows if x[1]["state"] == "open"), None)
        trial = next((x for x in rows if x[1]["state"] == "try-out"), None)
        doc.next([real and (f"{PROG} run {real[0]} --level {real[1]['name']} --contribute "
                            "--name \"Your Name\"", "the cheapest level that needs you"),
                  real and (f"{PROG} show {real[0]}", "its sheet"),
                  trial and (f"{PROG} run {trial[0]}", "first, the try-out: a few minutes")])
        return True, {"open": [{"case": n, **{k: r[k] for k in ("name", "state", "hours",
                                                                 "basis")}}
                               for n, r in rows]}, doc
    val = {n: c for n, c in cases.items() if c["kind"] != "export"}
    exp = {n: c for n, c in cases.items() if c["kind"] == "export"}
    doc.h("Validation cases", 2)
    doc.p("Every case can be run on your machine: the last column is the quickest "
          "level of each, as a command to copy.  Its numbers are checked against the "
          "stored ones, so you see whether you get the same answer.")
    doc.table(["case", "verdict", "levels", "try it"],
              [[n, c["verdict"], _levels_word(c["levels"]), _try_cell(c)]
               for n, c in val.items()])
    if exp:
        doc.h("Export checks", 3)
        doc.table(["check", "verdict", "levels"],
                  [[n, c["verdict"], _levels_word(c["levels"])] for n, c in exp.items()])
    quick = sorted(((c, _quickest(c)) for c in val.values()), key=lambda x: (
        x[1] is None, (x[1] or {}).get("state") != "try-out", (x[1] or {}).get("hours") or 1e9))
    first = quick[0][0]["case"] if quick and quick[0][1] else next(iter(val), None)
    doc.p(f"Levels that need volunteers with more cores: `{PROG} list --open`.")
    doc.next([first and (f"{PROG} run {first}", "the quickest run of all"),
              first and (f"{PROG} show {first}", "what it checks"),
              (f"{PROG} list --open", "levels that need volunteers")])
    return True, {"cases": {n: {k: c[k] for k in ("kind", "title", "verdict", "cheapest")}
                            | {"levels": [{k: r[k] for k in ("name", "state", "by", "hours")}
                                          for r in c["levels"]]}
                            for n, c in cases.items()}}, doc


def _cheap(c: dict) -> dict:
    return next(r for r in c["levels"] if r["name"] == c["cheapest"])


def cmd_show(args) -> tuple[bool, dict, out.Doc]:
    c = _case(args.case)
    doc = out.Doc().h(f"{c['case']}: {c['title']}", 2)
    facts = [f"verdict: **{c['verdict']}**"]
    if c["headline"]:
        facts.append(f"result: {c['headline']}")
    if c["category"]:
        facts.append(f"category: {c['category']}")
    sh = _sheet_module()
    sheet = sh.content(args.case) if args.case in sh.cases() else None   # one source (0199)
    if sheet and sheet["question"]:
        doc.p(f"**The question.** {sheet['question']}")
    doc.bullets(facts)
    if sheet and sheet["conditions"]:
        doc.h("Conditions", 3).table(["where", "what"],
                                     [[x["where"], x["what"]] for x in sheet["conditions"]])
    if sheet and sheet["gates"]:
        doc.h("Gates (fixed before any run), and the stored results", 3)
        doc.table(["quantity", "limit", "value", "verdict"],
                  [[g["quantity"], g["limit"], g["value"] or "—", g["verdict"] or "—"]
                   for g in sheet["gates"]])
    elif c["gates"]:
        doc.h("Gates (fixed before any run)", 3)
        doc.table(["quantity", "limit"], [[g["quantity"], g["limit"]] for g in c["gates"]])
    if c["checks"]:
        doc.h("Checks", 3).bullets(c["checks"] if isinstance(c["checks"][0], str)
                                   else [json.dumps(x) for x in c["checks"]])
    how = _how(c)
    q = _quickest(c)
    if q is not None:
        t = f" (about {_hours(q['hours'])})" if q["hours"] is not None else ""
        doc.h("Run it yourself", 3)
        doc.p(f"`{PROG} run {c['case']}` runs {q['name']}{t} on your machine and checks "
              "your numbers against the stored ones.  Any level below runs the same way "
              "with `--level`" + ("; `--stage` runs one step of it (mesh, setup, run, "
                                  "extract, evaluate)" if "stages" in how.values() else "")
              + ".")
    doc.h("Levels", 3)
    doc.table(["level", "cells", "result", "wall time", "run it"],
              [[r["name"], r["cells"], _state_word(r),
                (("~" if r["basis"] == "estimated" else "") + _hours(r["hours"]))
                if r["hours"] is not None else "—",
                out.code(f"{PROG} run {c['case']} --level {r['name']}")
                if r["name"] in how else "—"]
               for r in c["levels"]], align="lrlll")
    if c["lessons"]:
        doc.h("What to watch", 3).bullets(
            l if isinstance(l, str) else l.get("text", json.dumps(l)) for l in c["lessons"])
    links = [f"`{c['rel']}/{f}`" for f in ("README.md", "RESULTS.md")
             if (ROOT / c["rel"] / f).exists()]
    if links:
        doc.p("More: " + ", ".join(links) + ".")
    opens = [r for r in c["levels"] if r["state"] == "open"]
    steps = [q and (f"{PROG} run {c['case']}", f"run it: {q['name']}")]
    if opens:
        steps.append((f"{PROG} list --open", "levels that need volunteers"))
    if q is None:
        steps.append((f"{PROG} list", "a case to run"))
    doc.next(steps)
    return True, {k: c[k] for k in c if k != "rel"} | {"path": c["rel"]}, doc


def _contrib_doc(ok: bool, lines: list[str], title: str) -> out.Doc:
    doc = out.Doc().h(f"{title}: {'accepted' if ok else 'not accepted'}", 2)
    doc.bullets(l.strip() for l in lines if l.strip() not in ("accepted", "rejected:"))
    return doc


def cmd_check(args) -> tuple[bool, dict, out.Doc]:
    path = Path(args.file)
    if not path.is_file():
        raise CliError(f"no file {str(path)!r}", "give the .contrib.json that `run --contribute` wrote",
                       f"{PROG} check <case>-<level>.contrib.json")
    ok, lines = vol.check(path)
    doc = _contrib_doc(ok, lines, path.name)
    doc.next([(f"{PROG} list --open", "another level") if ok else
              (f"{PROG} doctor", "check the setup, then run the level again")])
    return ok, {"ok": ok, "report": lines}, doc


class _Progress:
    """The stages' own lines, to stderr, without their ``next:`` hints:
    the front door says what comes next."""

    def write(self, text: str) -> int:
        for line in text.splitlines(keepends=True):
            if "next:" in line:
                line = line[:line.index("next:")].rstrip(" ;")
                line = line + "\n" if line.strip() else ""
            sys.stderr.write(line)
        return len(text)

    def flush(self) -> None:
        sys.stderr.flush()


def _stage(i: int, n: int, text: str) -> None:
    out.progress(f"[{i}/{n}] {text}")


_STAGE_OPTIONS = ("stage", "from_", "to", "force", "store")


def _staged(args, offered: dict):
    """``(driver, level)`` when ``run`` runs a case's stages (task 0198):
    the case has them, and a stage option is given or the level isn't one
    offered to volunteers.  None for the volunteer flow."""
    given = [o for o in _STAGE_OPTIONS if getattr(args, o, None)]
    if not args.level or (args.level in offered and not given):
        if given and not args.level:
            raise CliError("the stage options need --level",
                           f"`{PROG} show {args.case}` lists the levels",
                           f"{PROG} run {args.case} --level <level> --stage <stage>")
        return None
    try:
        drv = vol.driver(args.case)
    except FileNotFoundError:
        return None
    if not hasattr(drv, "module"):                    # not on the driver interface (0213)
        if given:
            raise CliError(f"{args.case} doesn't run as stages yet",
                           "run it without the stage options", f"{PROG} run {args.case}")
        return None
    drv = drv.module
    levels = list(drv.LEVEL_ARGS)
    if args.level not in levels:
        raise CliError(_unknown(f"level of {args.case}", args.level, levels),
                       f"`{PROG} show {args.case}` lists them", f"{PROG} show {args.case}")
    return drv, args.level


def _stage_levels(case: str) -> list[str]:
    """The levels of *case*'s driver when it runs as stages (task 0213)."""
    try:
        drv = vol.driver(case)
    except FileNotFoundError:
        return []
    return list(drv.module.LEVEL_ARGS) if hasattr(drv, "module") else []


def _quantity(values: dict, name: str):
    """*name* in a level's *values*, or None if they don't have it; a
    dotted name goes into nested values (``all.l2``)."""
    got: object = values
    for key in name.split("."):
        if not isinstance(got, dict) or key not in got:
            return None
        got = got[key]
    return got


def _reproduce(drv, case: str, level: str, values: dict,
               gates: bool = True) -> tuple[bool | None, list, list]:
    """The re-run against the stored level: ``(reproduced, table rows,
    gate rows)``; reproduced is None with no stored level to compare.
    The gate rows are empty unless *gates*."""
    stored = vol.results_module()
    store = stored.Store(vol.VALIDATION / case / "results.json", case)
    old = (drv.stored_level(store.data, level) if hasattr(drv, "stored_level")
           else store.level(level))
    data = json.loads(json.dumps(store.data))
    if old is None and not gates:
        return None, [], []
    if old is None:                                    # the gates, with this level added
        data["levels"] = [*data["levels"], {**values, "name": level}]
        return None, [], [[r["quantity"], str(r["value"] or r["status"]),
                           r["verdict"] or "reported"] for r in drv.recheck(data)]
    rows, ok = [], True
    for q, tol in getattr(drv, "REPRODUCE", {}).items():
        was, now = _quantity(old, q), _quantity(values, q)
        if was is None or now is None:          # a level stored as a summary, say
            rows.append([q, "–" if was is None else f"{was:.7g}",
                         "–" if now is None else f"{now:.7g}", "", f"{tol:g}", "not compared"])
            continue
        diff = now / was - 1
        ok &= abs(diff) <= tol
        rows.append([q, f"{was:.7g}", f"{now:.7g}", f"{diff:+.1e}", f"{tol:g}",
                     "yes" if abs(diff) <= tol else "**no**"])
    if not gates:
        return ok, rows, []
    data["levels"] = [lv for lv in data["levels"] if lv["name"] != level] + [
        {**old, **values, "name": level}]
    gates = [[r["quantity"], str(r["value"] or r["status"]), r["verdict"] or "reported"]
             for r in drv.recheck(data)]
    return ok, rows, gates


def _run_stages(args, c: dict, drv, level: str) -> tuple[bool, dict, out.Doc]:
    """``run <case> --level L [--stage S | --from S --to S]``: the level's
    stages in its directory, each skipped when its stamp is current; with
    ``evaluate``, the comparison with the stored level and the gates'
    verdict.  ``results.json`` is written only with ``--store``."""
    iface = vol.driver_interface()
    st = iface.st
    names = iface.STAGES
    try:
        only = st.select(names, stage=args.stage, start=args.from_, stop=args.to)
    except st.StageError as e:
        raise CliError(str(e), f"the stages are {', '.join(names)}",
                       f"{PROG} run {args.case} --level {level} --stage mesh") from None
    whole = only == names
    d = (Path(args.dir) if args.dir else Path("runs") / f"{args.case}-{level}").resolve()
    from hexmesh.study.openfoam import runner as current
    if {"setup", "run", "extract"} & set(only):           # the solver's stages: its runner
        if args.case in vol.cards():
            card = vol.card(args.case)
            vol.use_runner(resolve_runner(card, args.runner), card["openfoam"]["version"],
                           args.allow_version)
        elif args.runner:                                  # no card yet (0179): as given
            from hexmesh.study.openfoam import set_runner
            set_runner(args.runner)
        elif vol.cards():                                  # no card: the project's OpenFOAM,
            of = next(iter(vol.cards().values()))["openfoam"]   # Docker if this one differs
            vol.use_runner(resolve_runner({"openfoam": of}, None), of["version"],
                           args.allow_version)
    stages = iface.stages(drv, current())
    lv = iface.level(drv, level, d, args.np or 1)
    out.progress(f"{args.case} {level}: stages {', '.join(only)} in {d}")
    try:
        with contextlib.redirect_stdout(_Progress()):
            done = st.run(stages, lv, only=only, force=args.force, say=out.progress)
    except st.StageError as e:
        raise CliError(str(e), "run the stages before it",
                       f"{PROG} run {args.case} --level {level} --to {args.stage or args.from_}"
                       ) from None
    doc = out.Doc().h(f"{args.case} {level}: stages", 2)
    doc.table(["stage", ""], [[n, done[n]] for n in only])
    result = {"case": args.case, "level": level, "stages": done, "dir": str(d)}
    ok = True
    if "evaluate" in only:
        values = json.loads((d / "level.json").read_text(encoding="utf-8"))
        reproduced, rows, gates = _reproduce(drv, args.case, level, values)
        if reproduced is None:
            doc.p(f"No stored level {level} to compare with.")
        elif not rows:
            reproduced = None
            doc.p(f"{args.case} names no quantities to compare (its driver's `REPRODUCE`).")
        else:
            ok = reproduced
            doc.h("Against the stored level", 3)
            doc.table(["quantity", "stored", "re-run", "difference", "tolerance", "within"],
                      rows)
            doc.p("**Reproduced.**" if ok else "**Not reproduced.**")
            doc.h("The gates, with this level", 3)
            doc.table(["quantity", "value", "verdict"], gates)
        result.update(reproduced=reproduced, values={k: v for k, v in values.items()
                                                     if k != "profile"})
        if args.store:
            stored = vol.results_module()
            store = stored.Store(vol.VALIDATION / args.case / "results.json", args.case)
            store.put(level, values, cores=lv.n_proc)
            doc.p(f"Stored in `{store.path.relative_to(vol.ROOT).as_posix()}`.")
    elif args.store:
        raise CliError("--store needs the evaluate stage", "run through evaluate",
                       f"{PROG} run {args.case} --level {level} --store")
    if whole and not args.keep:
        if vol.housekeeping().tidy(d):
            doc.p("Deleted the run directory; `--keep` keeps it.")
    else:
        doc.p(f"The level's files are in `{d}`.")
    steps = [(f"{PROG} show {args.case}", "the case's sheet")]
    if not ok:
        steps.insert(0, (f"{PROG} doctor", "check the setup"))
    doc.next(steps)
    return ok, result, doc


def cmd_run(args) -> tuple[bool, dict, out.Doc]:
    c = _case(args.case)
    offered = {r["name"]: r for r in c["levels"] if r["offered"]}
    if not args.level and not any(getattr(args, o, None) for o in _STAGE_OPTIONS):
        q = _quickest(c)                                   # run <case>: its quickest level
        if q is not None:
            args.level = q["name"]
            out.progress(f"{args.case}: its quickest level, {q['name']}"
                         + (f" (about {_hours(q['hours'])})" if q["hours"] is not None else "")
                         + f"; `{PROG} show {args.case}` lists the others")
    staged = _staged(args, offered)
    target = args.level or (c["cheapest"] if offered else None)
    if args.contribute and (staged or target not in offered):
        # decision 0061, task 0213: a contribution is for a level open to volunteers
        raise CliError(f"{args.case}" + (f" {target}" if target else "") + ": --contribute is "
                       "for a level open to volunteers, and this one isn't; its results are "
                       "the maintainers'", "run it without --contribute, or pick an open level",
                       f"{PROG} list --open")
    if staged:
        return _run_stages(args, c, *staged)
    if not offered:
        staged_levels = _stage_levels(args.case)
        if staged_levels:
            raise CliError(f"{args.case} offers no level to volunteers; its levels run "
                           f"as stages with --level ({', '.join(staged_levels)})",
                           "name a level; the solver levels may need --runner",
                           f"{PROG} run {args.case} --level {staged_levels[0]}")
        own = _driver_command(c, args)
        if own is not None:
            return _run_driver(args, *own)
        raise CliError(f"{args.case} has no level that runs from here yet",
                       "its levels are run by the maintainers' driver; pick a case with a "
                       "level to run", f"{PROG} list")
    level = args.level or c["cheapest"]
    if level not in offered:
        raise CliError(_unknown(f"level of {args.case}", level, sorted(offered)),
                       f"`{PROG} show {args.case}` lists them", f"{PROG} show {args.case}")
    req = offered[level]["requirements"]
    d = (Path(args.dir) if args.dir else Path("runs") / f"{args.case}-{level}").resolve()
    from hexmesh.study.openfoam import physical_cores
    card_cores = req["cores"]["value"]
    n_proc = args.np or card_cores
    if not args.np:
        n_proc = max(1, min(n_proc, physical_cores()))
    elif args.np > physical_cores():
        out.progress(f"warning: {args.np} MPI processes on {physical_cores()} physical cores: "
                     "more processes than cores slows the run; --np "
                     f"{physical_cores()} or fewer")
    d.parent.mkdir(parents=True, exist_ok=True)
    house = vol.housekeeping()
    synced = house.synced_folder(d)
    if synced:                                             # a warning, not an error (task 0208)
        out.progress(f"warning: {house.synced_warning(synced)}")
    ns = argparse.Namespace
    # The contribution file goes to the working folder only with --contribute (decision
    # 0061); without it, the record stays in the run folder, for check, and goes with it.
    where = Path.cwd() if args.contribute else d
    contrib = where / f"{args.case}-{level}.contrib.json"
    # the card's time is for the card's cores; say which the run uses when they differ
    est = _req_hours(req["wall_time"]).lstrip("~")
    out.progress(f"{args.case} {level}: {n_proc} MPI processes; the card estimates {est} "
                 f"on {card_cores} cores; in {d}" if n_proc != card_cores else
                 f"{args.case} {level}: {n_proc} MPI processes, the card estimates {est}; in {d}")
    with contextlib.redirect_stdout(_Progress()):          # the stages' own lines: progress
        if not (d / vol.STATE).exists():
            _stage(1, 4, "prepare: mesh, OpenFOAM case, job script")
            runner = resolve_runner(vol.card(args.case), args.runner)
            vol.cmd_prepare(ns(case=args.case, level=level, dir=d, mesh_only=False,
                               runner=runner, np=n_proc, allow_version=False))
        else:
            _stage(1, 4, f"prepare: done before, in {d}")
        _stage(2, 4, "run: the solver (rerun the same command to continue if stopped)")
        vol.cmd_run(ns(dir=d, extra=[], np=n_proc))
        _stage(3, 4, "collect: the run's record")
        vol.cmd_collect(ns(dir=d, extra=[], name=args.name, machine=args.machine,
                           no_machine=args.no_machine, out=where,
                           delete=args.contribute and not args.keep, keep=True))
        _stage(4, 4, "check: as the maintainers will")
        ok, lines = vol.check(contrib)
    if not args.contribute and not args.keep:
        vol.housekeeping().tidy(d)                        # the record goes with the folder
    trial = vol.is_try(args.case, level)
    doc = _contrib_doc(ok, lines, f"{args.case} {level}")
    if trial:
        doc.p("A try-out: nothing to send.")
    elif args.contribute:
        doc.p(f"Contribution: `{contrib.name}`.")
    else:
        doc.p("No contribution file: that takes `--contribute`."
              + (f"  The checked record is in `{contrib}`." if args.keep else ""))
    if args.contribute and ok and not trial:
        doc.p("Send it: attach the file to an issue labelled `volunteer-run` at "
              "https://github.com/sigveka/hexmesh/issues.")
    steps = [(f"{PROG} show {args.case}", "the case's sheet")]
    if trial and ok:
        steps.append((f"{PROG} list --open", "a level that needs volunteers"))
    elif not args.contribute and not trial and ok:
        steps.append((f"{PROG} run {args.case} --level {level} --contribute "
                      "--name \"Your Name\"", "credit and the file to send"))
    if not ok:
        steps.insert(0, (f"{PROG} doctor", "check the setup"))
    doc.next(steps)
    return ok, {"case": args.case, "level": level, "ok": ok, "report": lines,
                "contribution": contrib.name if args.contribute else None,
                "dir": str(d) if args.keep else None}, doc


def _runs_dir(args) -> Path:
    return Path(args.dir) if args.dir else Path("runs") / args.case


def _driver_command(c: dict, args) -> tuple[str, list[str]] | None:
    """``(level, argv)`` running *args.level* (else the quickest level it can
    name) with the case's own driver, for a case not yet on the stage
    interface (the tee, until task 0213): its ``level_argv``, into the run
    folder, the stored results untouched.  None when the driver can't name
    the level back."""
    try:
        drv = vol.driver(args.case)
    except FileNotFoundError:
        return None
    if not hasattr(drv, "level_argv"):
        return None
    names = [args.level] if args.level else [
        r["name"] for r in sorted(c["levels"], key=lambda r: r.get("hours") or 1e9)]
    for name in names:
        argv = drv.level_argv(name)
        if argv is not None:
            break
    else:
        return None
    runs = _runs_dir(args)
    extra = ["--np", str(args.np)] if args.np else []
    return name, [sys.executable, str(Path(drv.__file__).resolve()), *argv, *extra,
                  "--work", str(runs / "work"), "--json", str(runs / "results.json"),
                  "--keep-work"]


def _run_driver(args, level: str, argv: list[str]) -> tuple[bool, dict, out.Doc]:
    """Run *level* with the case's own driver, its output as progress."""
    import subprocess
    runs = _runs_dir(args)
    runs.mkdir(parents=True, exist_ok=True)
    out.progress(f"{args.case} {level}: with the case's own driver, in {runs.resolve()} "
                 "(the stored results are left alone)")
    r = subprocess.run(argv, stdout=sys.stderr, stderr=sys.stderr)
    ok = r.returncode == 0
    doc = out.Doc().h(f"{args.case} {level}: {'done' if ok else 'stopped'}", 2)
    doc.p(f"Results: `{(runs / 'results.json').as_posix()}`; the case: "
          f"`{(runs / 'work').as_posix()}`.  This case doesn't make a contribution file "
          "yet: its numbers are printed above, against the stored ones in "
          f"`{PROG} show {args.case}`.")
    doc.next([(f"{PROG} show {args.case}", "the stored numbers and the gates"),
              (f"{PROG} list", "another case to run")])
    return ok, {"case": args.case, "level": level, "ok": ok,
                "results": str(runs / "results.json")}, doc


def _stage_driver(case: str):
    """*case*'s driver module, when it runs as stages; else a CliError."""
    try:
        drv = vol.driver(case)
    except FileNotFoundError:
        drv = None
    if drv is None or not hasattr(drv, "module"):
        raise CliError(f"{case} doesn't run as stages yet", "pick a case that does",
                       f"{PROG} list")
    return drv.module


def _sample_files(drv, src: Path) -> dict[str, Path]:
    """The samples the evaluate stage reads (published path → the user's
    file): from directory *src* (or its ``samples/``), or *src* itself when
    the case has one set."""
    reads, _ = drv.FILES["evaluate"]
    sets = [r for r in (*reads, *drv.OPTIONAL.get("evaluate", ())) if r.startswith("samples/")]
    need = [r for r in reads if r.startswith("samples/")]
    if src.is_file():
        if len(need) != 1:
            raise CliError(f"{drv.CASE} reads {len(need)} samples files, not one",
                           "give the directory that holds them: " + ", ".join(
                               Path(r).name for r in need),
                           f"{PROG} compare {drv.CASE} <directory>")
        return {need[0]: src}
    base = src / "samples" if (src / "samples").is_dir() else src
    got = {r: base / Path(r).name for r in sets if (base / Path(r).name).is_file()}
    missing = [Path(r).name for r in need if r not in got]
    if missing:
        raise CliError(f"no {', '.join(missing)} in {base}",
                       "the bundle's README names each samples file and its columns",
                       f"{PROG} show {drv.CASE}")
    return got


def _compare_pairs(args, drv) -> list[tuple[str, Path]]:
    """``(level, samples)`` for each of the user's levels: ``--level L DIR``,
    repeated, or the positional samples with one ``--level L`` (or the
    case's default level)."""
    given = args.level or []
    default = getattr(drv, "COMPARE_LEVEL", next(iter(drv.LEVEL_ARGS)))
    example = f"{PROG} compare {args.case} --level {default} <directory>"
    if any(len(g) > 2 for g in given):
        raise CliError("--level takes a level and, optionally, its samples directory",
                       "repeat --level for each level", example)
    if args.samples is not None:
        if len(given) > 1 or any(len(g) == 2 for g in given):
            raise CliError("give the samples either after the case (one level) or after "
                           "each --level, not both", "for several levels, --level L DIR "
                           "for each", example)
        pairs = [(given[0][0] if given else default, Path(args.samples))]
    else:
        if not given or any(len(g) == 1 for g in given):
            raise CliError("no samples directory", "give it after the case, or after each "
                           "--level", example)
        pairs = [(g[0], Path(g[1])) for g in given]
    names = [lv for lv, _ in pairs]
    for lv, src in pairs:
        if lv not in drv.LEVEL_ARGS:
            raise CliError(_unknown(f"level of {args.case}", lv, list(drv.LEVEL_ARGS)),
                           f"`{PROG} show {args.case}` lists them", f"{PROG} show {args.case}")
        if not src.exists():
            raise CliError(f"no {src}", "give the directory with your samples files",
                           f"{PROG} compare {args.case} --level {lv} <directory>")
    if len(set(names)) != len(names):
        raise CliError("a level given twice", "one samples directory per level", example)
    return pairs


def _evaluate_samples(drv, case: str, level: str, src: Path, d: Path) -> dict:
    """*src*'s samples evaluated as level *level*, in *d*: the values."""
    files = _sample_files(drv, src)
    reads = set(drv.FILES["evaluate"][0])
    if src.is_dir() and (src / "mesh.json").is_file() and "mesh.json" in reads:
        files["mesh.json"] = src / "mesh.json"          # the user's own mesh's record
    iface = vol.driver_interface()
    st = iface.st
    before = tuple(n for n in iface.STAGES[:iface.STAGES.index("evaluate")]
                   if set(drv.FILES[n][1]) & (reads - set(files)))
    if set(before) & set(iface.SOLVER_STAGES):
        raise CliError(f"{case}'s evaluate reads more than the samples and the mesh "
                       f"(the {', '.join(n for n in before if n in iface.SOLVER_STAGES)} "
                       "stage's files)", "this case can't be compared from samples yet",
                       f"{PROG} show {case}")
    lv = iface.level(drv, level, d)
    for rel, path in files.items():
        (d / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, d / rel)
    only = (*before, "evaluate", "plot")
    out.progress(f"{case} {level}: {', '.join(only)} on the samples in {src}")
    try:
        with contextlib.redirect_stdout(_Progress()):
            st.run(iface.stages(drv), lv, only=only, say=out.progress)
    except st.StageError as e:
        raise CliError(str(e), "check the samples against the bundle's README",
                       f"{PROG} show {case}") from None
    return json.loads((d / "level.json").read_text(encoding="utf-8"))


def _gate_levels(drv, data: dict) -> tuple[str, ...]:
    """The levels a case's gates are judged on: the driver's
    ``GATE_LEVELS``, else every stored level it can run."""
    return tuple(getattr(drv, "GATE_LEVELS", None)
                 or [lv["name"] for lv in data["levels"] if lv["name"] in drv.LEVEL_ARGS])


def _fmt(v) -> str:
    return "–" if v is None else (f"{v:.7g}" if isinstance(v, float) else str(v))


def cmd_compare(args) -> tuple[bool, dict, out.Doc]:
    """``compare <case> --level L DIR …`` (or ``<case> DIR --level L``):
    another solver's samples, evaluated as ours are.  Each level's values
    beside our same level's; the gates judged on the user's levels alone,
    and only when they include every level the gates need (decision
    0063); otherwise "incomplete"."""
    _case(args.case)
    drv = _stage_driver(args.case)
    pairs = _compare_pairs(args, drv)
    root = (Path(args.dir) if args.dir else Path("runs") / f"{args.case}-compare").resolve()
    one = len(pairs) == 1 and args.dir
    stored = vol.results_module()
    store = stored.Store(vol.VALIDATION / args.case / "results.json", args.case)
    doc = out.Doc().h(f"{args.case}: your samples, {', '.join(lv for lv, _ in pairs)}", 2)
    levels, payload = [], []
    for level, src in pairs:
        d = root if one else root / level
        values = _evaluate_samples(drv, args.case, level, src, d)
        old = (drv.stored_level(store.data, level) if hasattr(drv, "stored_level")
               else store.level(level))
        other = old is not None and "cells" in old and values.get("cells") not in (
            None, old["cells"])
        reproduced, rows, _ = (None, [], []) if other else \
            _reproduce(drv, args.case, level, values, gates=False)
        errs = [[k, _fmt(None if old is None else _quantity(old, k)), _fmt(_quantity(values, k))]
                for k in getattr(drv, "LEVEL_ERRORS", ())]
        doc.h(f"Level {level}", 3)
        if other:
            doc.p(f"Your mesh (its `mesh.json`) has {values['cells']} cells, ours "
                  f"{old['cells']}: our values are of a different mesh.")
        if errs:
            doc.table(["quantity", "ours", "yours"], errs)
        if other:
            pass
        elif reproduced is None:
            doc.p(f"No stored level {level} to compare with.")
        elif rows:
            doc.table(["quantity", "ours", "yours", "difference", "tolerance", "within"], rows)
            doc.p("**The same values as ours.**" if reproduced else
                  "Not the same values as ours (outside our reproduction tolerances); the "
                  "gates below judge your levels on their own.")
        doc.p(f"Values in `{d / 'level.json'}`"
              + (f", plots in `{d / 'plots'}`." if (d / "plots").is_dir() else "."))
        levels.append({**values, "name": level})
        payload.append({"level": level, "dir": str(d), "reproduced": reproduced,
                        "errors": errs,
                        "values": {k: v for k, v in values.items() if k != "profile"}})
    need = _gate_levels(drv, store.data)
    missing = [n for n in need if n not in {lv for lv, _ in pairs}]
    ours = drv.recheck(store.data)
    if missing:
        verdict = "incomplete"
        gates = [[r["quantity"], f"not judged (needs {', '.join(missing)})",
                  "not judged"] for r in ours if r["verdict"]]
    else:
        # the user's levels alone: none of ours, nor our records kept under their names
        data = json.loads(json.dumps(store.data))
        data["levels"] = levels
        data["extra"] = {k: v for k, v in data.get("extra", {}).items()
                         if k not in drv.LEVEL_ARGS}
        rows = drv.recheck(data)
        gates = [[r["quantity"], str(r["value"] or r["status"]), r["verdict"] or "reported"]
                 for r in rows]
        verdict = "fail" if any(g[2] == "fail" for g in gates) else "pass"
    doc.h("The gates, on your levels", 3)
    doc.table(["quantity", "value", "verdict"], gates)
    doc.p({"pass": "**Verdict: pass.**", "fail": "**Verdict: fail.**",
           "incomplete": f"**Verdict: incomplete.**  The gates are judged on a series of "
                         f"your own levels: {', '.join(need)}.  Give "
                         f"{', '.join(missing)} too (`--level L DIR` for each)."}[verdict])
    doc.next([(f"{PROG} show {args.case}", "the case's sheet")])
    return verdict != "fail", {"case": args.case, "levels": payload, "gates": gates,
                               "gate_levels": list(need), "missing": missing,
                               "verdict": verdict}, doc


def _sheet_module():
    return vol._load("sheet", vol.VALIDATION / "tools" / "sheet.py")


def cmd_sheet(args) -> tuple[bool, dict, out.Doc]:
    """``sheet <case> [--write]``: the case's sheet (its question,
    conditions, reference, gates and verdict); ``--write`` puts it into the
    case's README, and with no case writes every sheet and the scorecard."""
    sh = _sheet_module()
    if args.case is None:
        if not args.write:
            raise CliError("which case?", "give one, or --write for every case's sheet",
                           f"{PROG} sheet poiseuille")
        paths = [sh.write(c) for c in sh.cases()] + [sh.write_scorecard()]
        doc = out.Doc().h("Sheets written", 2).bullets(
            f"`{p.relative_to(ROOT).as_posix()}`" for p in paths)
        return True, {"written": [str(p) for p in paths]}, doc
    _case(args.case)
    if args.case not in sh.cases():
        raise CliError(f"{args.case} has no sheet (an export check)",
                       "its README and RESULTS.md say what it checks",
                       f"{PROG} show {args.case}")
    c = sh.content(args.case)
    if args.write:
        path = sh.write(args.case)
        return True, c, out.Doc().p(f"Written into `{path.relative_to(ROOT).as_posix()}`.")
    doc = out.Doc().h(f"{args.case}: {c['title']}", 2)
    doc.p(f"**The question.** {c['question']}")
    doc.p(f"Verdict: **{c['status']}**" + (f"; {c['headline']}" if c["headline"] else ""))
    if c["conditions"]:
        doc.h("Conditions", 3).table(["where", "what"],
                                     [[x["where"], x["what"]] for x in c["conditions"]])
    if c["gates"]:
        doc.h("Gates, and the stored results against them", 3).table(
            ["quantity", "limit", "value", "verdict"],
            [[g["quantity"], g["limit"], g["value"] or "—", g["verdict"] or "—"]
             for g in c["gates"]])
    doc.p("The words: `validation/GLOSSARY.md`.")
    doc.next([(f"{PROG} show {args.case}", "its levels and how to run one")])
    return True, c, doc


def cmd_bundle(args) -> tuple[bool, dict, out.Doc]:
    """``bundle <case> [--level L]``: the level's mesh in each format,
    ``problem.json``, the reference, example samples and a README, for
    another solver."""
    _case(args.case)
    drv = _stage_driver(args.case)
    level = args.level or getattr(drv, "COMPARE_LEVEL", next(iter(drv.LEVEL_ARGS)))
    if level not in drv.LEVEL_ARGS:
        raise CliError(_unknown(f"level of {args.case}", level, list(drv.LEVEL_ARGS)),
                       f"`{PROG} show {args.case}` lists them", f"{PROG} show {args.case}")
    iface = vol.driver_interface()
    bundle = vol._load("bundle", vol.VALIDATION / "tools" / "bundle.py")
    dest = (Path(args.out) if args.out else Path("bundles")).resolve() / f"{args.case}-{level}"
    work = dest.parent / f".{args.case}-{level}-mesh"
    out.progress(f"{args.case} {level}: the mesh stage, then the bundle in {dest}")
    try:
        with contextlib.redirect_stdout(_Progress()):
            iface.run_stages(drv, level, work, only=("mesh",), runner="-", say=out.progress)
            got = bundle.make(drv, cases_module().path(args.case, ROOT), level, dest, work)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    archive = shutil.make_archive(str(dest), "zip", dest.parent, dest.name)
    doc = out.Doc().h(f"{args.case} {level}: the bundle", 2)
    doc.table(["file", "what it is"], [[f"mesh/{n}", w] for n, w in got["meshes"]]
              + [["problem.json", "the problem in physical terms"]]
              + ([["reference.csv", "the reference"]] if got["reference"] else [])
              + ([["samples/", "an example of each samples file, from our run"]]
                 if got["example"] else [])
              + [["README.md", "what to run, the boundary conditions in four codes' terms, "
                               "the samples to write"]])
    doc.p(f"In `{dest}`, and zipped as `{Path(archive).name}`.")
    doc.next([(f"{PROG} compare {args.case} <your samples> --level {level}",
               "judge your solver's samples")])
    return True, {"case": args.case, "level": level, "dir": str(dest), "zip": archive,
                  "files": got}, doc


def cmd_dev(args) -> int:
    """The maintainers' tools, each with its own arguments and output."""
    rest = args.rest
    if args.tool == "docs":
        return vol.cmd_docs(argparse.Namespace())
    if args.tool == "local-check":
        spec = importlib.util.spec_from_file_location("local_check", ROOT / "tools" / "local_check.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.main(rest)
    mod = importlib.import_module(f"validation.tools.{args.tool}")
    return mod.main(rest) if args.tool != "summary" else mod.main()


COMMANDS = {"doctor": cmd_doctor, "list": cmd_list, "show": cmd_show, "run": cmd_run,
            "check": cmd_check, "compare": cmd_compare, "bundle": cmd_bundle,
            "sheet": cmd_sheet}


def _common(prefix: str = "") -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("--json", action="store_true", dest=f"{prefix}json",
                   help="print the JSON envelope (also HEXMESH_OUTPUT=json)")
    p.add_argument("--debug", action="store_true", dest=f"{prefix}debug",
                   help="show the traceback of an error")
    return p


def _examples(*lines: str) -> str:
    return "examples:\n" + "\n".join(f"  {PROG} {l}" for l in lines) + \
        f"\n\nOn Windows (PowerShell) write `{'py' if os.name != 'nt' else 'python3'} -m " \
        "validation` for the same."


def parser() -> argparse.ArgumentParser:
    raw = argparse.RawDescriptionHelpFormatter
    ap = argparse.ArgumentParser(
        prog=PROG, formatter_class=raw, parents=[_common("top_")],
        description="The validation cases: does hexmesh give the right answer, and how close?",
        epilog=_examples("doctor", "list", "run poiseuille"))
    sub = ap.add_subparsers(dest="command", metavar="COMMAND", title="commands")

    def add(name, purpose, *examples):
        return sub.add_parser(name, help=purpose, description=purpose, parents=[_common()],
                              formatter_class=raw, epilog=_examples(*examples))
    add("doctor", "Check this machine can run a case: Python, NumPy, gmsh, the OpenFOAM "
                  "runner (Docker), free disk, cores.", "doctor")
    p = add("list", "Every case: its verdict, levels and the command to try it.", "list",
            "list --open")
    p.add_argument("--open", action="store_true", help="only the levels open to volunteers, "
                                                       "cheapest first")
    p = add("show", "A case's sheet: verdict, gates, levels and the command for each.",
            "show poiseuille")
    p.add_argument("case", help="the case, as `list` names it")
    p = add("run", "Run a case's level: prepare, solve, collect, check.  Rerun the same "
                   "command to continue.  A case that runs as stages (Poiseuille) runs any "
                   "of its levels, or some of its stages, and compares it with the stored "
                   "level.", "run poiseuille",
            "run helical_pipe --level re3000_n24 --np 64 --contribute --name \"Ada L.\"",
            "run poiseuille --level coarse --from extract --to evaluate")
    p.add_argument("case", help="the case, as `list` names it")
    p.add_argument("--level", help="the level (default: the quickest)")
    p.add_argument("--np", type=int, help="MPI processes (default: the level's, capped at "
                                          "this machine's physical cores)")
    p.add_argument("--runner", help="native, path, docker:IMAGE or apptainer:IMAGE "
                                    "(default: found, as doctor reports)")
    p.add_argument("--dir", help="the run directory (default: runs/<case>-<level>)")
    p.add_argument("--keep", action="store_true", help="keep the run directory afterwards")
    p.add_argument("--contribute", action="store_true",
                   help="for a level open to volunteers: write the contribution file, to send")
    p.add_argument("--name", help="your name, for the credit")
    p.add_argument("--machine", help="a label for the machine in the credit, e.g. "
                   "'cluster X, 2x EPYC 7763'")
    p.add_argument("--no-machine", action="store_true",
                   help="leave out the machine record (OS, CPU model and count, memory, the "
                        "Docker engine's CPUs and memory, the Slurm allocation)")
    staged = p.add_argument_group(
        "stages", "for a case that runs as stages (Poiseuille): mesh, setup, run, extract, "
                  "evaluate, plot.  Each is skipped when its inputs haven't changed")
    staged.add_argument("--stage", help="run only this stage")
    staged.add_argument("--from", dest="from_", metavar="STAGE", help="the first stage to run")
    staged.add_argument("--to", metavar="STAGE", help="the last stage to run")
    staged.add_argument("--force", action="store_true", help="run them even if up to date")
    staged.add_argument("--store", action="store_true",
                        help="write the level into the case's results.json (maintainers)")
    p.add_argument("--allow-version", action="store_true",
                   help="run with another OpenFOAM version than the card's")
    p = add("check", "Check a contribution file, as the maintainers will.",
            "check poiseuille-try_np2.contrib.json")
    p.add_argument("file", help="the .contrib.json that run --contribute wrote")
    p = add("compare", "Another solver's samples, evaluated as ours: each level's values "
                       "beside ours, and the gates judged on your levels alone once you give "
                       "every level they need.",
            "compare poiseuille --level coarse run1/ --level medium run2/ --level fine run3/")
    p.add_argument("case", help="the case, as `list` names it")
    p.add_argument("samples", nargs="?",
                   help="for one level: the directory with your samples files (or its "
                        "samples/), or the file, for a case with one")
    p.add_argument("--level", nargs="+", action="append", metavar=("LEVEL", "DIR"),
                   help="a level your mesh is, and its samples directory; repeat for each "
                        "level (with the samples after the case: the level alone; default: "
                        "the case's)")
    p.add_argument("--dir", help="where the evaluation goes (default: runs/<case>-compare/, "
                                 "a directory per level)")
    p = add("sheet", "A case's sheet: what it asks, its conditions, its reference, its gates "
                     "and whether the stored results meet them.",
            "sheet stenosis")
    p.add_argument("case", nargs="?", help="the case, as `list` names it")
    p.add_argument("--write", action="store_true",
                   help="write it into the case's README (with no case: every sheet, and the "
                        "scorecard in validation/README.md)")
    p = add("bundle", "A case's level for another solver: its mesh in each format, the "
                      "problem, the reference, example samples and a README.",
            "bundle poiseuille --level coarse")
    p.add_argument("case", help="the case, as `list` names it")
    p.add_argument("--level", help="the level (default: the case's)")
    p.add_argument("--out", help="where the bundle goes (default: bundles/)")
    p = sub.add_parser("dev", help="The maintainers' tools: " + ", ".join(DEV) + ".",
                       description="The maintainers' tools.", formatter_class=raw,
                       epilog="tools:\n" + "\n".join(f"  {k:12s} {v}" for k, v in DEV.items()))
    p.add_argument("tool", choices=list(DEV))
    p.add_argument("rest", nargs=argparse.REMAINDER, help="the tool's own arguments")
    return ap


def _emit(payload: dict) -> None:
    out.write(json.dumps(payload, indent=1, sort_keys=True, ensure_ascii=False, default=str)
              + "\n")


def _error_doc(e, command, debug: str | None) -> out.Doc:
    doc = out.Doc().h(f"Error: {e}", 2)
    fix = getattr(e, "fix", None) or getattr(e, "hint", None)
    doc.bullets([f"fix: {fix}"] if fix else [])
    if debug:
        doc.code_block(debug)
    else:
        doc.p("Add `--debug` for the details.")
    steps = [getattr(e, "command", None)]
    if command:
        steps.append(f"{PROG} {command} --help")
    return doc.next(steps)


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    args = parser().parse_args(argv)
    if args.command == "dev":
        return cmd_dev(args)
    as_json = out.json_mode(getattr(args, "json", False) or args.top_json)
    debug = getattr(args, "debug", False) or args.top_debug
    head = {"version": __version__, "command": args.command}
    from hexmesh.study.definition import StudyError
    try:
        ok, result, doc = (COMMANDS[args.command] if args.command else cmd_start)(args)
    except KeyboardInterrupt:
        out.write(f"\nStopped.  Rerun the same command to continue: {PROG} "
                  f"{' '.join(argv)}\n", sys.stderr)
        return EXIT_STOPPED
    except (CliError, vol.VolunteerError, StudyError) as e:
        if as_json:
            _emit({**head, "ok": False, "error": {"message": str(e),
                                                   "fix": getattr(e, "fix", None)}})
        else:
            out.write(_error_doc(e, args.command, traceback.format_exc() if debug else None)
                      .render(color=out.use_color(sys.stderr)), sys.stderr)
        return EXIT_INVALID
    except Exception as e:                                    # noqa: BLE001
        message = f"{type(e).__name__}: {e}"
        if as_json:
            _emit({**head, "ok": False, "error": {"message": message, "fix": None}})
        else:
            err = CliError(message, "run `doctor`; if it is ready, report this with --debug's "
                                    "output", f"{PROG} doctor")
            out.write(_error_doc(err, args.command, traceback.format_exc() if debug else None)
                      .render(color=out.use_color(sys.stderr)), sys.stderr)
        return EXIT_NOT_READY
    if as_json:
        _emit({**head, "ok": ok, "result": result})
    else:
        out.write(doc.render(color=out.use_color()))
    if ok:
        return EXIT_OK
    return EXIT_NOT_READY if args.command == "doctor" else EXIT_INVALID

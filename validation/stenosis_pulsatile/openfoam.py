"""The pulsatile stenosis's OpenFOAM stages: setup, run, extract (task 0213).

``setup``: gmshToFoam with the boundary roles, checkMesh, pimpleFoam's
dictionaries with a ``sets`` function object (the axis, the r = 0.48 D
probe and the station diameters), from rest.  A level at a smaller
Courant number starts instead from its base level's last state, the
sibling directory ``../<base>/case`` (run the base level first, and keep
it).  ``run``: one period at a time, stopping at each target phase to
write and sample, until periodic (each period judged on its samples);
the Womersley inlet on ``boundaryData`` written a period ahead.
``extract``: the sets at the last period's phases; ``solver.json``.
"""
from __future__ import annotations

import importlib.util
import json
import math
import re
import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hexmesh.study import openfoam as of                       # noqa: E402


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


wom = _load("womersley_openfoam", ROOT / "validation/womersley/openfoam.py")  # task 0067
sten_q = _load("stenosis_quantities", ROOT / "validation/stenosis/quantities.py")

CASE = "case"
SAMPLE = "postProcessing/sample"

CONTROL = """application     pimpleFoam;
startFrom       latestTime;
startTime       0;
stopAt          endTime;
endTime         {end};
deltaT          {dt};
adjustTimeStep  yes;
maxCo           {co};
writeControl    adjustableRunTime;
writeInterval   {write};
purgeWrite      0;
writeFormat     ascii;
writePrecision  12;
writeCompression off;
timeFormat      general;
timePrecision   12;
runTimeModifiable false;
functions
{{
    sample
    {{
        type            sets;
        libs            (sampling);
        writeControl    writeTime;
        interpolationScheme cellPoint;
        setFormat       raw;
        fields          (U);
        sets
        {{
{sets}
        }}
    }}
}}
"""

LINE = "            {name} {{ type uniform; axis {axis}; start ({a}); end ({b}); nPoints {n}; }}"


def sets_text(problem: dict) -> str:
    eps = 1e-6
    s = problem["samples"]
    lines = [LINE.format(name=n, axis="x", a=" ".join(f"{v}" for v in s[n]["start"]),
                         b=" ".join(f"{v}" for v in s[n]["end"]), n=s[n]["n"])
             for n in ("axis", "probe")]
    for name, st in s.items():
        if name.startswith("station"):
            x = st["point"][0]
            rx = float(sten_q.radius(x)) - eps
            lines.append(LINE.format(name=name, axis="y", a=f"{x} {-rx} 0", b=f"{x} {rx} 0",
                                     n=st["n"]))
    return "\n".join(lines)


U0 = """dimensions      [0 1 -1 0 0 0 0];
internalField   uniform (0 0 0);
boundaryField
{
    fluid_inlet
    {
        type            timeVaryingMappedFixedValue;
        mapMethod       nearest;
        offset          (0 0 0);
        value           uniform (0 0 0);
    }
    fluid_outlet { type zeroGradient; }
    fluid_wall   { type noSlip; }
}
"""


def write_control(case: Path, problem: dict, end: float, write: float, dt: float,
                  co: float) -> None:
    (case / "system/controlDict").write_text(
        of.header("dictionary", "controlDict", "system")
        + CONTROL.format(end=of.num(end), dt=of.num(dt), co=of.num(co), write=of.num(write),
                         sets=sets_text(problem)), encoding="utf-8", newline="\n")


def write_case(case: Path, problem: dict, dt: float, co: float) -> None:
    """Dictionaries (before gmshToFoam, which needs controlDict), from rest."""
    for d in ("0", "constant", "system"):
        (case / d).mkdir(parents=True, exist_ok=True)
    files = {
        "system/fvSchemes": of.header("dictionary", "fvSchemes", "system") + wom.SCHEMES,
        "system/fvSolution": of.header("dictionary", "fvSolution", "system") + wom.SOLUTION,
        "constant/transportProperties": of.header("dictionary", "transportProperties",
                                                  "constant")
        + f"transportModel  Newtonian;\nnu              {of.num(problem['fluid']['kinematic_viscosity'])};\n",
        "constant/turbulenceProperties": of.header("dictionary", "turbulenceProperties",
                                                   "constant")
        + "simulationType  laminar;\n",
        "constant/momentumTransport": of.header("dictionary", "momentumTransport", "constant")
        + "simulationType  laminar;\n",
        "0/U": of.header("volVectorField", "U", "0") + U0,
        "0/p": of.header("volScalarField", "p", "0") + wom.P0,
    }
    for name, text in files.items():
        (case / name).write_text(text, encoding="utf-8", newline="\n")
    write_control(case, problem, end=dt, write=dt, dt=dt, co=co)


def inlet_centres(case: Path) -> np.ndarray:
    mesh = case / "constant/polyMesh"
    pts, faces = of.read_points(mesh / "points"), of.read_faces(mesh / "faces")
    ids = of.read_patch_faces(mesh / "boundary", "fluid_inlet")
    c, _ = of.face_geometry(pts, [faces[i] for i in ids])
    return c


def write_inlet(case: Path, xi: np.ndarray, t0: float, t1: float, period: float,
                samples: int, exact_u, tidy) -> None:
    """boundaryData for [t0, t1] (and one sample either side) on a grid of
    *samples* per period; older times are removed (each run reads the list
    once, at its start)."""
    bd = case / "constant/boundaryData/fluid_inlet"
    bd.mkdir(parents=True, exist_ok=True)
    pts = bd / "points"
    if not pts.exists():
        pts.write_text(wom._header("vectorField", "points") + f"{len(xi)}\n(\n"
                       + wom._vectors(xi) + "\n)\n", encoding="utf-8", newline="\n")
    h = period / samples
    i0, i1 = math.floor(t0 / h) - 1, math.ceil(t1 / h) + 1
    keep = {wom.time_name(max(i, 0) * h) for i in range(i0, i1 + 1)}
    for d in bd.iterdir():
        if d.is_dir() and d.name not in keep:
            tidy(d)
    r = np.hypot(xi[:, 1], xi[:, 2])
    for i in range(max(i0, 0), i1 + 1):
        t = i * h
        d = bd / wom.time_name(t)
        if d.exists():
            continue
        d.mkdir()
        u = np.zeros_like(xi)
        u[:, 0] = exact_u(r, t)
        (d / "U").write_text(wom._header("vectorField", "U") + f"{len(u)}\n(\n"
                             + wom._vectors(u) + "\n)\n", encoding="utf-8", newline="\n")


def _times(root: Path) -> list[float]:
    return sorted(float(d.name) for d in root.iterdir() if d.is_dir()
                  and re.fullmatch(r"[\d.e+-]+", d.name) and d.name != "0")


def current_time(case: Path) -> float:
    t = _times(case)
    return t[-1] if t else 0.0


def run_to(case: Path, problem: dict, n_proc: int, end: float, dt: float, co: float,
           tag: str) -> tuple[float, int]:
    """Advance to *end*, writing there (and only there); returns the
    solver's execution time and its number of time steps."""
    t = current_time(case)
    write_control(case, problem, end=end, write=end - t, dt=dt, co=co)
    log = of.run_solver(case, "pimpleFoam", n_proc=n_proc, log=f"log.pimpleFoam.{tag}")
    return float(re.findall(r"ExecutionTime = ([\d.e+-]+) s", log)[-1]), len(
        re.findall(r"^Time = ", log, re.M))


def prune(case: Path, keep: float, tidy) -> None:
    """Drop written times before *keep* (the period's start)."""
    for d in case.iterdir():
        if d.is_dir() and re.fullmatch(r"[\d.e+-]+", d.name) and d.name != "0" \
                and float(d.name) < keep - 1e-9:
            tidy(d)


def read_set(case: Path, t: float, name: str) -> np.ndarray:
    """Columns (coordinate, Ux, Uy, Uz) of sampled set *name* at time *t*."""
    base = case / "postProcessing/sample"
    d = min((p for p in base.iterdir() if p.is_dir()), key=lambda p: abs(float(p.name) - t))
    if abs(float(d.name) - t) > 1e-6:
        raise FileNotFoundError(f"no sample at t = {t} in {base}")
    return np.loadtxt(d / f"{name}_U.xy")


def setup(d: Path, problem: dict, timing: dict, remove) -> None:
    """The case in ``d/case``; ``d/setup.json`` holds checkMesh's facts, or
    for a warm start the restart time, and the march's start.  *timing*:
    ``period``, ``dt`` (the first step), ``co``, and ``base`` for a warm
    start."""
    d = Path(d)
    case = d / CASE
    remove(case)
    period = timing["period"]
    if timing.get("base"):
        src = d.parent / timing["base"] / CASE
        if not src.exists():
            raise FileNotFoundError(f"{src} isn't there: a level at a smaller Courant number "
                                    f"starts from its base level's last state, so run "
                                    f"{timing['base']} first and keep its directory")
        # the level's periodic state, run on at a smaller Courant number
        shutil.copytree(src, case, ignore=shutil.ignore_patterns("log.*", "postProcessing"))
        warm = current_time(case)
        # periods start on a period boundary, so the targets stay at their
        # phases: the next one after the restart time
        facts = {"warm_from": warm, "start": math.ceil(warm / period - 1e-9) * period}
    else:
        case.mkdir(parents=True)
        mesh = json.loads((d / "mesh.json").read_text(encoding="utf-8"))
        write_case(case, problem, dt=timing["dt"], co=timing["co"])
        msh = (d / mesh["files"]["gmsh2"]).resolve()
        # every hex right-handed: skip gmshToFoam's orientation test (task 0108)
        retyped = of.convert(case, msh,
                             keep_orientation=mesh["quality"]["min_scaled_jacobian"] > 0)
        check = of.foam("checkMesh", case, log="log.checkMesh")
        facts = {"retyped": retyped,
                 "cells_foam": int(re.search(r"cells:\s+(\d+)", check).group(1)),
                 "mesh_ok": "Mesh OK." in check,
                 "max_non_orthogonality": float(
                     re.search(r"non-orthogonality Max: ([\d.e+-]+)", check).group(1)),
                 "start": 0.0}
    (d / "setup.json").write_text(json.dumps(facts, indent=1), encoding="utf-8", newline="\n")


def _block(text: str, name: str) -> tuple[int, int]:
    """Where patch *name*'s ``{ … }`` entry is in a field file's text."""
    m = re.search(rf"^\s*{re.escape(name)}\s*\{{", text, re.M)
    if m is None:
        raise ValueError(f"no {name} entry")
    depth = 0
    for j in range(m.end() - 1, len(text)):
        depth += {"{": 1, "}": -1}.get(text[j], 0)
        if depth == 0:
            return m.start(), j + 1
    raise ValueError(f"{name}'s entry isn't closed")


def map_start(d: Path, src: Path, period: float) -> dict:
    """Task 0197's start: the source level's last state (its periodic one,
    at the last target phase) mapped onto this level's mesh at the same
    time, so the phase carries over (``mapFields -consistent``: the same
    geometry, another mesh).  The inlet keeps this level's
    ``timeVaryingMappedFixedValue`` entry.  Returns the restart time and
    the first period's start, as a warm start's (:func:`setup`)."""
    case = Path(d) / CASE
    src = Path(src).resolve()
    name = max((p.name for p in src.iterdir() if p.is_dir() and p.name != "0"
                and re.fullmatch(r"[\d.e+-]+", p.name)), key=float)
    target = case / name
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(case / "0", target)             # this level's fields, read at *name*
    own = (target / "U").read_text(encoding="utf-8")
    of.foam(f"mapFields {src} -consistent -sourceTime latestTime", case, log="log.mapFields",
            mounts=[src])
    mapped = (target / "U").read_text(encoding="utf-8")
    a, b = _block(mapped, "fluid_inlet")
    c, e = _block(own, "fluid_inlet")
    (target / "U").write_text(mapped[:a] + own[c:e] + mapped[b:], encoding="utf-8", newline="\n")
    warm = float(name)
    # periods start on a period boundary, the next one after the restart time
    return {"warm_from": warm, "start": math.ceil(warm / period - 1e-9) * period}


def samples(d: Path, problem: dict, write_samples, out: Path, times: list[float]) -> None:
    """``out/samples/<set>.csv``: each set at *times*, as the function
    object wrote it (coordinate and Ux)."""
    case = Path(d) / CASE
    for name, s in problem["samples"].items():
        rows = []
        for t in times:
            a = read_set(case, t, name)
            rows += zip([t] * len(a), a[:, 0], a[:, 1])
        write_samples(Path(out) / "samples" / f"{name}.csv", s["columns"], rows)


def run(d: Path, problem: dict, timing: dict, n_proc: int, exact_u, write_samples, judge,
        change, tidy, march) -> None:
    """pimpleFoam one period at a time (*march*, the shared loop:
    ``validation/tools/march.py``), stopping at each target phase, until
    periodic: *judge(probe)* is the period's rows from its samples in
    *probe*, *change(prev, cur)* their change.  ``run.json``: the march."""
    import time as clock
    d = Path(d)
    case = d / CASE
    stop = problem["time"]["stop"]
    targets, period, co = stop["phases"], timing["period"], timing["co"]
    max_periods = timing.get("max_periods") or stop["max_periods"]
    # a mapped start (task 0197) writes start.json; else setup's start
    begun = d / "start.json" if (d / "start.json").exists() else d / "setup.json"
    start = json.loads(begun.read_text(encoding="utf-8"))["start"]
    xi = inlet_centres(case)
    probe = d / "probe"

    def one(periods: list) -> dict:
        p = len(periods) + 1
        t0 = start + (p - 1) * period
        # from the restart time: the previous period's last sample
        write_inlet(case, xi, min(t0, current_time(case)), t0 + period, period,
                    stop["inlet_samples"], exact_u, tidy)
        times, w0, wall, steps = [], clock.time(), 0.0, 0
        for ph in targets:
            t = t0 + ph * period
            if t > current_time(case) + 1e-9:      # a resumed period skips the phases it reached
                ex, n = run_to(case, problem, n_proc, t, timing["dt"], co, f"{p}.{ph:.4f}")
                wall += ex
                steps += n
            times.append(t)
        samples(d, problem, write_samples, probe, times)
        rows = judge(probe)
        rec = {"period": p, "wall_time": clock.time() - w0, "times": times, "rows": rows,
               "keep": t0 + targets[-1] * period, "exec_time": wall, "time_steps": steps}
        if periods:
            rec["change"] = change(periods[-1]["rows"], rows)
            print(f"[{d.name}] period {p}: change {rec['change']:.2e}", flush=True)
        else:
            print(f"[{d.name}] period {p} done", flush=True)
        return rec

    def after(periods: list, done: bool) -> None:
        prune(case, keep=periods[-1]["keep"], tidy=tidy)

    # periods.json: a stopped run resumes after its last period (task 0197)
    periods = march(one, stop=lambda r: bool(r) and r[-1].get("change", 1.0)
                    < stop["periodic_change"],
                    limit=lambda r: len(r) >= max_periods, after=after,
                    record=d / "periods.json")
    tidy(probe)
    last = periods[-1]
    (d / "run.json").write_text(json.dumps({
        "periods": len(periods), "periodic": last.get("change", 1.0) < stop["periodic_change"],
        "periodic_change": last.get("change"),
        "exec_time": sum(r.get("exec_time", 0.0) for r in periods),
        "time_steps": sum(r.get("time_steps", 0) for r in periods),
        "wall_time_per_period": [r["wall_time"] for r in periods],
        "changes": [r.get("change") for r in periods], "times": last["times"],
    }, indent=1), encoding="utf-8", newline="\n")


def extract(d: Path, problem: dict, write_samples) -> None:
    """``samples/<set>.csv`` at the last period's phases, and ``solver.json``."""
    d = Path(d)
    facts = json.loads((d / "setup.json").read_text(encoding="utf-8"))
    if (d / "start.json").exists():               # a mapped start (task 0197)
        facts.update(json.loads((d / "start.json").read_text(encoding="utf-8")))
    march = json.loads((d / "run.json").read_text(encoding="utf-8"))
    samples(d, problem, write_samples, d, march["times"])
    (d / "solver.json").write_text(json.dumps({**facts, **march}, indent=1), encoding="utf-8",
                                   newline="\n")

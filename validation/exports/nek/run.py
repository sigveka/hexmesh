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
Nek5000: the second-order (Hex27) export checked end to end (decision
0057, task 0189).

    docker build -t hexmesh-nek5000:19.0 validation/exports/nek
    python3 validation/exports/nek/run.py --jobs 4

**The mesh** is a straight pipe, R = 0.5 and 1.5 long, from hexmesh at
``order=2``, written as gmsh MSH 2.2 (Hex27, its walls Quad9) and turned
into Nek's ``.re2`` by Nek's own ``gmsh2nek``, its ends a periodic pair.
Mesh ``a<k>``: ``n_arc = n_radial = 2k``, 3k layers.

**The import:** ``gmsh2nek``'s hexahedra and Nek's elements must both be
``cell_count()``, the wall group a boundary by name and tag, every
periodic face mapped, and no element with a vanishing Jacobian.

**The solve:** the start-up of Poiseuille flow (Szymański 1932): from
rest, a constant body force f = 8νU/R² with ν = 0.01, so the steady flow
would have U_b = 1 and u_c = 2.  At t = 2 the centreline velocity and the
bulk velocity have exact values from a Bessel series.  Unlike steady
Poiseuille, which is a quadratic and exact for any polynomial order
N ≥ 2, the start-up is not a polynomial: its error falls spectrally in N
until it reaches the geometry's error.  Each level runs twice on the same
mesh: with the Hex27 mesh's curved edges (``curved``), and with every edge
made straight in ``usrdat`` (``straight``: the Hex8 geometry), so the
curved geometry's effect is measured, not assumed.

U_b is the flow over πR², the specified radius (decision 0063).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from hexmesh import Assembly, PipeSpec, Session, Straight      # noqa: E402


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


stored = _load("stored", "validation/tools/results.py")            # results.json (task 0093)

IMAGE = "hexmesh-nek5000:19.0"   # built from ./Dockerfile (Nek5000 v19.0, pinned tarball and base)
VERSION = "v19.0"
R = 0.5
LENGTH = 1.5                     # per mesh level k: 3k layers (Nek needs 3 or more periodic layers)
NU = 0.01
FORCE = 8 * NU * 1.0 / R ** 2    # steady U_b = 1, u_c = 2
T_END = 2.0
DT = 1.0e-3                      # BDF3: 2000 steps to T_END
#: the levels: (geometry, mesh k, polynomial order N)
LEVELS = ([("curved", k, n) for k in (1, 2) for n in range(3, 10)]
          + [("straight", k, n) for k in (1, 2) for n in (5, 7, 9)])
ERROR_MAX = 1e-3                 # u_c and U_b at t = 2, the finest curved level
GROUPS = ("fluid_inlet", "fluid_outlet", "fluid_wall")
WALL = "fluid_wall"

USR = (HERE / "pipe.usr").read_text(encoding="utf-8")
PAR = """\
[GENERAL]
stopAt = endTime
endTime = {t_end}
dt = {dt}
timeStepper = bdf3
writeControl = runTime
writeInterval = 1000
userParam01 = {straight}

[PROBLEMTYPE]
equation = incompNS

[PRESSURE]
residualTol = 1e-11

[VELOCITY]
density = 1.0
viscosity = -{re:g}
residualTol = 1e-11
"""


def name(geometry: str, k: int, n: int) -> str:
    return f"{geometry}_a{k}_N{n}"


def parse(level: str) -> tuple[str, int, int]:
    m = re.fullmatch(r"(curved|straight)_a([1-9])_N([2-9]|1[0-5])", level)
    if not m:
        raise ValueError(f"nek has no level {level!r}: curved|straight _a<k> _N<order>, "
                         "e.g. curved_a1_N5")
    return m[1], int(m[2]), int(m[3])


def assembly(k: int) -> Assembly:
    spec = PipeSpec(n_arc=2 * k).core("fluid", radius=R, n_radial=2 * k)
    asm = Assembly(spec, direction=[1, 0, 0], up=[0, 0, 1])
    asm.add(Straight(LENGTH, n_layers=3 * k))
    return asm


def meshes():
    """(label, caption, build) per mesh shown in README.md."""
    return [("pipe", "The periodic pipe, a1 (60 Hex27 elements), as Nek reads it",
             lambda: assembly(1))]


# --- exact values ---------------------------------------------------------------------

def exact(t: float = T_END, terms: int = 200) -> dict:
    """Szymański's start-up from rest at time *t*: u_c and U_b, in units
    where the steady flow has U_b = 1."""
    from scipy.special import j1, jn_zeros
    lam = jn_zeros(0, terms)
    e = [math.exp(-x * x * NU * t / R ** 2) for x in lam]
    u_c = 2 * (1 - sum(8 / (x ** 3 * j1(x)) * w for x, w in zip(lam, e)))
    u_b = 1 - sum(32 / x ** 4 * w for x, w in zip(lam, e))
    return {"t": t, "u_c": float(u_c), "u_b": float(u_b)}


# --- the mesh: hexmesh, then gmsh2nek and genmap in the image --------------------------

def _docker(d: Path, script: str) -> subprocess.CompletedProcess:
    cmd = ["docker", "run", "--rm", "-u", f"{os.getuid()}:{os.getgid()}", "-e", "HOME=/work",
           "-v", f"{d.resolve()}:/work", IMAGE, "sh", "-c", script]
    return subprocess.run(cmd, capture_output=True, text=True)


def physical(msh: Path) -> dict[str, int]:
    """An MSH 2.2 file's physical group names → tags."""
    lines = msh.read_text(encoding="utf-8").splitlines()
    a = lines.index("$PhysicalNames")
    out = {}
    for line in lines[a + 2:lines.index("$EndPhysicalNames")]:
        _, tag, label = line.split(maxsplit=2)
        out[label.strip('"')] = int(tag)
    return out


def write_mesh(d: Path, k: int) -> dict:
    """Level *k*'s mesh in *d*: ``pipe.msh`` (MSH 2.2, Hex27), then
    ``pipe.re2`` (gmsh2nek, the ends a periodic pair) and ``pipe.ma2``
    (genmap).  Returns what the import showed."""
    import gmsh
    d.mkdir(parents=True, exist_ok=True)
    asm = assembly(k)
    with Session(f"nek-{k}"):
        asm.mesh(order=2)
        gmsh.option.setNumber("Mesh.MshFileVersion", 2.2)
        gmsh.option.setNumber("Mesh.Binary", 0)
        gmsh.write(str(d / "pipe.msh"))
    tags = physical(d / "pipe.msh")
    answers = f"3\npipe\n1\n{tags['fluid_inlet']} {tags['fluid_outlet']}\n{LENGTH} 0 0\n"
    out = _docker(d, f"printf '{answers}' | gmsh2nek; printf 'pipe\\n0.01\\n' | genmap")
    log = out.stdout + out.stderr
    (d / "log.gmsh2nek").write_text(log, encoding="utf-8", newline="\n")
    if out.returncode or not (d / "pipe.re2").exists() or not (d / "pipe.ma2").exists():
        raise RuntimeError(f"gmsh2nek or genmap failed: see {d / 'log.gmsh2nek'}")
    (d / "pipe.msh").unlink()                  # 0.1-1 MB; the .re2 is what Nek reads
    hexes = re.search(r"total hex element number is\s+(\d+)", log)
    named = dict(re.findall(r"^\s*(fluid_\w+)\s+(\d+)\s*$", log, re.M))
    return {"k": k, "cells": asm.cell_count(), **stored.counts(asm),
            "gmsh2nek_hexahedra": int(hexes[1]) if hexes else 0,
            "boundaries": {n: int(t) for n, t in named.items()},
            "periodic_mapped": "did not map" not in log and "EORROR" not in log}


# --- the case: SIZE, .usr, .par, makenek, nek5000 -------------------------------------

def size(n: int, elements: int) -> str:
    """Nek's SIZE for polynomial order *n* and *elements*, one process."""
    t = (HERE / "SIZE").read_text(encoding="utf-8")
    t = re.sub(r"parameter \(lx1=\d+\)", f"parameter (lx1={n + 1})", t)
    t = re.sub(r"parameter \(lxd=\d+\)", f"parameter (lxd={(3 * (n + 1) + 1) // 2})", t)
    return re.sub(r"parameter \(lelg=\d+\)", f"parameter (lelg={elements})", t)


def solve(d: Path, mesh_dir: Path, geometry: str, n: int, elements: int,
          dt: float = DT) -> dict:
    """Level (*geometry*, *n*) on the mesh in *mesh_dir*, in *d*."""
    d.mkdir(parents=True, exist_ok=True)
    for f in ("pipe.re2", "pipe.ma2"):
        shutil.copy(mesh_dir / f, d / f)
    (d / "SIZE").write_text(size(n, elements), encoding="utf-8", newline="\n")
    (d / "pipe.usr").write_text(USR, encoding="utf-8", newline="\n")
    par = PAR.format(t_end=T_END, dt=dt, re=1 / NU,       # Nek: viscosity -x is 1/x
                     straight=int(geometry == "straight"))
    (d / "pipe.par").write_text(par, encoding="utf-8", newline="\n")
    start = time.monotonic()
    out = _docker(d, "makenek pipe > log.makenek 2>&1 && "
                     "printf 'pipe\\n/work/\\n' > SESSION.NAME && "
                     "mpirun -np 1 ./nek5000 > log.nek5000 2>&1")
    wall = time.monotonic() - start
    log = (d / "log.nek5000").read_text(encoding="utf-8", errors="replace") \
        if (d / "log.nek5000").exists() else ""
    rows = [[float(v) for v in m.split()] for m in re.findall(r"^ HEXMESH (.+)$", log, re.M)]
    if out.returncode or not rows:
        raise RuntimeError(f"nek5000 failed ({out.returncode}): see {d}/log.makenek, log.nek5000")
    t, u_c, u_b, area = rows[-1]
    nelgv = re.search(r"nelgt/nelgv/lelt:\s+\d+\s+(\d+)", log)
    right = re.search(r"Right-handed check complete for\s+(\d+) elements\. OK\.", log)
    ex = exact(t)
    return {"geometry": geometry, "n": n, "t": t, "dt": dt, "u_c": u_c, "u_b": u_b,
            "area": area, "area_err": area / (math.pi * R ** 2) - 1,
            "u_c_exact": ex["u_c"], "u_b_exact": ex["u_b"],
            "u_c_err": u_c / ex["u_c"] - 1, "u_b_err": u_b / ex["u_b"] - 1,
            "nek_elements": int(nelgv[1]) if nelgv else 0,
            "right_handed": int(right[1]) if right else 0,
            "jacobian_ok": "Vanishing Jacobian" not in log and "negative Jacobian" not in log,
            "steps": len(re.findall(r"^Step\s+\d+", log, re.M)) or round(t / dt),
            "solve_s": wall}


def run_level(level: str, work: Path) -> dict:
    geometry, k, n = parse(level)
    mesh_dir = work / f"mesh_a{k}"
    meta = json.loads((mesh_dir / "meta.json").read_text(encoding="utf-8"))
    d = work / level
    if d.exists():
        shutil.rmtree(d)
    return {**meta, **solve(d, mesh_dir, geometry, n, meta["cells"])}


def prepare_mesh(k: int, work: Path) -> dict:
    mesh_dir = work / f"mesh_a{k}"
    if (mesh_dir / "meta.json").exists():
        return json.loads((mesh_dir / "meta.json").read_text(encoding="utf-8"))
    if mesh_dir.exists():
        shutil.rmtree(mesh_dir)
    meta = write_mesh(mesh_dir, k)
    (mesh_dir / "meta.json").write_text(json.dumps(meta), encoding="utf-8", newline="\n")
    return meta


# --- analysis -------------------------------------------------------------------------

def finest(levels: list[dict], geometry: str = "curved") -> dict | None:
    rows = [r for r in levels if r["geometry"] == geometry]
    return max(rows, key=lambda r: (r["k"], r["n"])) if rows else None


def spectral(levels: list[dict]) -> dict:
    """Per mesh and geometry: each quantity's error against the exact
    value, and its difference from the same mesh's highest N (the
    discretisation error on that fixed geometry), against N."""
    out = {}
    for g, k in sorted({(r["geometry"], r["k"]) for r in levels}):
        rows = sorted((r for r in levels if r["geometry"] == g and r["k"] == k),
                      key=lambda r: r["n"])
        top = rows[-1]
        out[f"{g}_a{k}"] = {
            **{q: [[r["n"], r[f"{q}_err"]] for r in rows] for q in ("u_c", "u_b")},
            **{f"{q}_from_top": [[r["n"], abs(r[q] - top[q])] for r in rows[:-1]]
               for q in ("u_c", "u_b")}}
    return out


def geometry_order(levels: list[dict], geometry: str) -> dict:
    """The order in h of the section's area error and of u_c's and U_b's
    errors at the highest N, from mesh a1 to a2 (ratio 2)."""
    tops = {k: max((r for r in levels if r["geometry"] == geometry and r["k"] == k),
                   key=lambda r: r["n"], default=None) for k in (1, 2)}
    if None in tops.values():
        return {}
    return {q: math.log2(tops[1][q] / tops[2][q]) for q in ("area_err", "u_c_err", "u_b_err")}


def recheck(data: dict) -> list[dict]:
    """The import at each mesh; u_c and U_b at t = 2 within ERROR_MAX at
    the finest curved level; the straight-sided floor reported."""
    out, seen = [], set()
    levels = sorted(data["levels"], key=lambda r: (r["k"], r["geometry"], r["n"]))
    for lv in levels:
        if lv["k"] in seen:
            continue
        seen.add(lv["k"])
        ok = (lv["gmsh2nek_hexahedra"] == lv["cells"] == lv["nek_elements"]
              == lv["right_handed"] and WALL in lv["boundaries"] and lv["periodic_mapped"]
              and lv["jacobian_ok"])
        out.append(stored.row(f"import (a{lv['k']}): Hex27, boundaries, periodic pair, Jacobian",
                              gate="gmsh2nek's and Nek's elements = cell_count(), all "
                                   "right-handed, the wall by name, every periodic face "
                                   "mapped, no vanishing Jacobian",
                              ok=ok, value=f"{lv['nek_elements']} / {lv['cells']}",
                              note=", ".join(f"{k} {v}" for k, v in sorted(lv["boundaries"].items()))))
    for name_, d in spectral(levels).items():
        drop = d["u_c_from_top"]
        if name_.startswith("curved") and len(drop) >= 4:
            (n0, e0), (n1, e1) = drop[0], drop[3]
            top = len(drop) + n0                         # the highest N, the reference
            out.append(stored.row(f"|u_c(N) - u_c({top})| on {name_}, N = {n0} to {n1}",
                                  value=f"{e0:.1e} to {e1:.1e}",
                                  note=f"{math.log10(e0 / e1) / (n1 - n0):.2f} decades per order: "
                                       "spectral, on the fixed geometry"))
    for geometry in ("curved", "straight"):
        if o := geometry_order(levels, geometry):
            out.append(stored.row(f"order in h of the geometry's error ({geometry}, a1 to a2)",
                                  value=f"{o['u_b_err']:.2f}",
                                  note=f"section area {o['area_err']:.2f}, u_c {o['u_c_err']:.2f}"
                                       + (" (quadratic edges: 4)" if geometry == "curved"
                                          else " (straight edges: 2)")))
    for geometry in ("curved", "straight"):
        lv = finest(levels, geometry)
        if lv is None:
            continue
        tag = f"{geometry}, a{lv['k']}, N = {lv['n']}"
        for q, label in (("u_c_err", "u_c(2)"), ("u_b_err", "U_b(2)")):
            if geometry == "curved":
                out.append(stored.row(f"{label} against the exact start-up ({tag})",
                                      gate=f"|e| <= {ERROR_MAX:g}", ok=abs(lv[q]) <= ERROR_MAX,
                                      value=f"{lv[q]:+.2e}", note=f"section area {lv['area_err']:+.1e}"))
            else:
                out.append(stored.row(f"{label} against the exact start-up ({tag})",
                                      value=f"{lv[q]:+.2e}",
                                      note=f"straight edges: section area {lv['area_err']:+.1e}"))
    return out


def table(levels: list[dict]) -> str:
    lines = ["| level | elements | N | section area | u_c(2) error | U_b(2) error | solve |",
             "|---|---|---|---|---|---|---|"]
    for r in sorted(levels, key=lambda r: (r["geometry"], r["k"], r["n"])):
        lines.append(f"| {name(r['geometry'], r['k'], r['n'])} | {r['cells']} | {r['n']} | "
                     f"{r['area_err']:+.2e} | {r['u_c_err']:+.2e} | {r['u_b_err']:+.2e} | "
                     f"{r['solve_s']:.0f} s |")
    return "\n".join(lines)


def _environment(store) -> dict:
    return {**store.start, "nek5000": f"{IMAGE} (Nek5000 {VERSION}, ./Dockerfile)",
            "runner": "docker"}


# --- volunteer runs (validation/volunteer.py; decision 0044, task 0179) -------------

def check_level(level: str) -> None:
    """Raise ``ValueError`` unless this driver can build *level*."""
    parse(level)


def prepare(level: str, d: Path, mesh_only: bool = False) -> dict:
    """Write *level*'s mesh (``.re2``, ``.ma2``) under *d*."""
    _, k, _ = parse(level)
    prepare_mesh(k, d)
    return {"msh": d / f"mesh_a{k}" / "pipe.re2", "check": None}


def run(level: str, d: Path, n_proc: int) -> None:
    """Solve *level* under *d* (one process); values to d/level.json."""
    (d / "level.json").write_text(json.dumps(run_level(level, d)), encoding="utf-8",
                                  newline="\n")


def collect(level: str, d: Path) -> dict:
    path = d / "level.json"
    if not path.exists():
        raise ValueError(f"{level} isn't finished: run the job again")
    return {"values": json.loads(path.read_text(encoding="utf-8")), "extra": {}}


def recompute(values: dict) -> dict:
    """What a level's stored numbers must equal, from its own values."""
    ex = exact(values["t"])
    return {"cells": assembly(values["k"]).cell_count(),
            "u_c_err": values["u_c"] / ex["u_c"] - 1, "u_b_err": values["u_b"] / ex["u_b"] - 1,
            "area_err": values["area"] / (math.pi * R ** 2) - 1}


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.strip().split("\n\n")[0])
    ap.add_argument("--levels", nargs="+", default=[name(*lv) for lv in LEVELS],
                    help="levels geometry_a<k>_N<order> (default: every planned one)")
    ap.add_argument("--work", type=Path, default=HERE / "work",
                    help="folder for the meshes and each level's Nek case (default: "
                         "validation/exports/nek/work/, not committed); deleted once stored, "
                         "unless --keep-work")
    ap.add_argument("--jobs", type=int, default=1,
                    help="levels solved at once, one process each (check other runs first, "
                         "CLAUDE.md)")
    stored.add_arguments(ap, HERE)
    args = ap.parse_args(argv)
    for level in args.levels:
        check_level(level)
    store = stored.Store(args.json, "nek_poiseuille")
    store.put_extra("method", {"image": IMAGE, "nek5000": VERSION, "nu": NU, "force": FORCE,
                               "t": T_END, "dt": DT, "time_stepper": "bdf3",
                               "exact": exact(),
                               "error_max": ERROR_MAX})
    todo = [lv for lv in args.levels
            if not ((s := store.level(lv)) and s["precision"] == stored.FULL)]
    for k in sorted({parse(lv)[1] for lv in todo}):
        meta = prepare_mesh(k, args.work)
        print(f"[a{k}] {meta['gmsh2nek_hexahedra']} Hex27 of {meta['cells']}, boundaries "
              f"{meta['boundaries']}, periodic {meta['periodic_mapped']}", flush=True)

    def one(level: str) -> tuple[str, dict]:
        return level, run_level(level, args.work)

    with ThreadPoolExecutor(max_workers=max(args.jobs, 1)) as pool:
        for level, r in pool.map(one, todo):
            # levels run side by side: each one's own build and solve time
            store.put(level, r, env=_environment(store), wall_s=r["solve_s"], cores=1)
            print(f"[{level}] u_c {r['u_c_err']:+.2e}, U_b {r['u_b_err']:+.2e}, area "
                  f"{r['area_err']:+.2e}, {r['solve_s']:.0f} s", flush=True)
            if not args.keep_work:
                stored.remove_work(args.work / level)
    if not args.keep_work:
        for d in args.work.glob("mesh_a*"):
            stored.remove_work(d)
    store.put_extra("spectral", spectral(store.levels()))
    print(table(store.levels()))
    for r in recheck(store.data):
        print(f"{r['quantity']}: {r['value']} ({r['verdict']}); {r['note']}")
    return store.data


if __name__ == "__main__":
    main()

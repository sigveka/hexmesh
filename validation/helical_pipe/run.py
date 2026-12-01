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
Laminar flow in a helical pipe: hexmesh's SplinePipe on the SIET coil
(De Amicis et al. 2014), against Ito's correlation (task 0075).

The coil is the one measured at SIET (De Amicis et al. 2014, Table 2):
tube diameter d = 12.53 mm, helix diameter 1 m, pitch 0.8 m per turn
(κa = 0.0118, λ = τ/κ = 0.255).  A ``SplinePipe`` runs through
``PER_TURN`` points per turn of the exact helix, clamped to the helix
tangent at both ends.  A short straight before it carries a Poiseuille
inlet profile.

Steady laminar ``simpleFoam`` at Re = U_b d / ν = 1800, 2400 and 3000.
That is De = Re √(r/R) = 201, 269 and 336, inside the paper's measured
laminar range (Re ≈ 1750–3200).

The friction factor comes from turn-averaged pressures.  With the flow
developed, p = P(s) + F(section position), with F the same at every
turn (helical symmetry).  So the volume mean of p over one turn of cells
minus the mean over the next is the pressure drop over one turn length
L_turn, and f_D = Δp d / (L_turn · ½ U_b²).  f is reported for every
pair of consecutive turns, so the development is visible.  The gated
value is the pair ``GATED_PAIR``, away from the inlet and the outlet.

Gates (design answer to Q2, fixed before the runs): f within 5 % of Ito
(1959) at each Re, at the finest level; f converging (task 0089) at each
Re; the spline within 0.1 % of d of the helix.  The digitised measured
points of the paper's Fig. 12 (``data/``) are reported, not gated.

Each n_arc 24 solve starts from the converged n_arc 16 field, mapped
(``MAP_FROM``; design answer to Q4).  The flow is steady, so the start
changes only the path to convergence.  The n_arc 16 source is solved
again for the purpose, and its f is checked against the stored level's.

Each solve runs in chunks of ``CHUNK`` (50) steps (design answer to
Q5).  After each chunk the latest fields are kept, older times deleted,
and f appended to the case's ``f_history.json`` (stored in the level as
``f_history``).  An interrupted level (a timeout, a stopped night)
resumes from its latest time when the driver is run again with the same
``--work``; it loses at most one chunk.  (Its run stage starts again
and resumes; delete the level's ``stamps/run.json`` if it was recorded.)

Run as stages (task 0213, on 0198's):

========  ======================  =============================================
stage     code                    writes
========  ======================  =============================================
mesh      ``mesh.py``             ``mesh/mesh.msh`` (and ``mesh/source.{msh,json}``), ``mesh.json``
setup     ``openfoam.py``         ``case/`` (and ``source/``), ``setup.json``
run       ``openfoam.py``         ``run.json`` (the chunks; ``source.json``)
extract   ``openfoam.py``         ``samples/cells.csv``, ``solver.json``
evaluate  ``quantities.py``       ``level.json`` (and ``extra.json``)
plot      ``quantities.py``       ``plots/f_history.png``
========  ======================  =============================================

Levels ``re<Re>_n<n_arc>``.  The step limit is ``problem.json``'s.

Run:   python3 validation/helical_pipe/run.py --np 4      # n_arc 12, 16, 24
       python3 -m validation run helical_pipe --level re1800_n8
Recheck: python3 -m validation.tools.recheck helical_pipe
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hexmesh.study.openfoam import V2406, set_runner          # noqa: E402


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


conv = _load("convergence", ROOT / "validation/tools/convergence.py")    # task 0089
stored = _load("stored", ROOT / "validation/tools/results.py")          # task 0093
house = _load("housekeeping", ROOT / "validation/tools/housekeeping.py")  # task 0208
st = _load("stages", ROOT / "validation/tools/stages.py")
drv_ = _load("driver", ROOT / "validation/tools/driver.py")             # the interface (0213)
march_ = _load("march", ROOT / "validation/tools/march.py")   # the chunked run (0213)
mesh_ = _load("helical_pipe_mesh", HERE / "mesh.py")
foam_ = _load("helical_pipe_openfoam", HERE / "openfoam.py")
qty = _load("helical_pipe_quantities", HERE / "quantities.py")

# the names the tests and the gallery use
D, A, R_C, B, TURNS, L_TURN, L_IN, U_B = (qty.D, qty.A, qty.R_C, qty.B, qty.TURNS, qty.L_TURN,
                                          qty.L_IN, qty.U_B)
RES, GATED_PAIR, DEV_LIMIT, F_LIMIT, END_TIME = (qty.RES, qty.GATED_PAIR, qty.DEV_LIMIT,
                                                 qty.F_LIMIT, qty.END_TIME)
LAYERS_PER_TURN, DATA = qty.LAYERS_PER_TURN, qty.DATA
area_ratio, helix, tangent, project, ito, read_data, friction, derived = (
    qty.area_ratio, qty.helix, qty.tangent, qty.project, qty.ito, qty.read_data, qty.friction,
    qty.derived)
PER_TURN, LEVELS, MAP_FROM, LAYERS_IN = mesh_.PER_TURN, mesh_.LEVELS, mesh_.MAP_FROM, mesh_.LAYERS_IN
spline_points, spline_deviation, assembly, meshes = (mesh_.spline_points, mesh_.spline_deviation,
                                                     mesh_.assembly, mesh_.meshes)
CHUNK = qty.PROBLEM["time"]["stop"]["chunk"]
_vec = foam_._vec
CONTROL, SCHEMES, SOLUTION, U0, P0 = (foam_.CONTROL, foam_.SCHEMES, foam_.SOLUTION, foam_.U0,
                                      foam_.P0)
PROBLEM = qty.PROBLEM

# --- the driver interface (validation/tools/driver.py, task 0213) ------------------

CASE = "helical_pipe"
LEVEL_ARGS = {f"re{re_}_n{n}": {"level": f"re{re_}_n{n}", "re": re_, "n_arc": n}
              for re_ in RES for n in LAYERS_PER_TURN}
#: ``python3 -m validation run helical_pipe --level L`` reproduces the stored
#: level when these are within these tolerances, relative to the stored
#: value (stored at full precision on v2406)
REPRODUCE = {"f": 1e-6}
MSH = mesh_.MSH
FILES = {
    "mesh": ((), (MSH, "mesh.json")),
    "setup": ((MSH, "mesh.json"), ("case/", "setup.json")),
    "run": (("case/",), ("run.json",)),
    "extract": (("case/", "setup.json", "run.json"), ("samples/cells.csv", "solver.json")),
    "evaluate": (("samples/cells.csv", "solver.json", "mesh.json"), ("level.json",)),
    "plot": (("level.json",), ("plots/f_history.png",)),
}
#: a mapped start's source mesh and its record (mesh.py)
OPTIONAL = {"setup": (mesh_.SOURCE_MSH, mesh_.SOURCE_JSON), "run": (mesh_.SOURCE_JSON,)}
_OF = st.code(HERE / "openfoam.py", ROOT / "hexmesh/study/openfoam.py",
              ROOT / "validation/tools/march.py", HERE / "problem.json")
_QTY = st.code(HERE / "quantities.py", HERE / "problem.json")
SOURCES = {"mesh": st.code(HERE / "mesh.py", HERE / "quantities.py", HERE / "problem.json",
                           ROOT / "hexmesh"),
           "setup": (*_OF, *_QTY), "run": (*_OF, *_QTY), "extract": _OF, "evaluate": _QTY,
           "plot": _QTY}


def _self():
    """This driver as the interface's functions take it."""
    import types
    return types.SimpleNamespace(**globals())


def mesh(lv) -> None:
    mesh_.mesh(lv.dir, lv.args["re"], lv.args["n_arc"])


def setup(lv) -> None:
    t0 = tangent(0.0)
    foam_.setup(lv.dir, PROBLEM, lv.args["re"], (helix(0.0) - L_IN * t0, t0), house.remove)


def run(lv) -> None:
    probe = lv.dir / "probe"

    def measure(case):
        foam_.samples(case, PROBLEM, st.write_samples, probe)
        f = qty.samples_friction(probe, st.read_samples)["f_per_pair"][GATED_PAIR]
        house.tidy(probe)
        return f

    def stored_f():
        n_src = MAP_FROM[lv.args["n_arc"]]
        ref = stored.Store(HERE / "results.json", CASE).level(f"re{lv.args['re']}_n{n_src}")
        return None if ref is None else ref["f"]
    foam_.run(lv.dir, PROBLEM, lv.n_proc, measure, stored_f, house.tidy, march_.march)


def extract(lv) -> None:
    foam_.extract(lv.dir, PROBLEM, st.write_samples)


def evaluate(lv) -> None:
    qty.evaluate(lv.dir, lv.args, st.read_samples)


def plot(lv) -> None:
    qty.plot(lv.dir)


# --- analysis -----------------------------------------------------------------

def analyse(levels: list[dict]) -> dict:
    """Richardson on f at each Re (n_arc 12, 16, 24: ratios 4/3, 1.5)."""
    out = {}
    for re_ in RES:
        rows = sorted((r for r in levels if r["re"] == re_ and r["n_arc"] in LEVELS),
                      key=lambda r: r["n_arc"])
        if [r["n_arc"] for r in rows] == list(LEVELS):
            out[str(re_)] = conv.richardson(*(r["f"] for r in rows),
                                            r21=LEVELS[2] / LEVELS[1], r32=LEVELS[1] / LEVELS[0])
    return out


def table(levels: list[dict]) -> str:
    lines = ["| Re | n_arc | cells | f per turn pair | f (gated pair) | Ito | vs Ito | "
             "fc/fs | steps |", "|---|---|---|---|---|---|---|---|---|"]
    for r in sorted(levels, key=lambda r: (r["re"], r["n_arc"])):
        pairs = ", ".join(f"{x:.5f}" for x in r["f_per_pair"])
        lines.append(f"| {r['re']} | {r['n_arc']} | {r['cells']} | {pairs} | {r['f']:.5f} | "
                     f"{r['f_ito']:.5f} | {r['f_err_ito']:+.2%} | {r['fc_over_fs']:.3f} | "
                     f"{r['steps']} |")
    return "\n".join(lines)


def recheck(data: dict) -> list[dict]:
    """The gates from ``results.json`` (task 0075, design answer Q2): the
    spline within 0.1 % of d of the helix; at each Re, f converging and,
    at the finest level, within 5 % of Ito.  The digitised measured
    points (Fig. 12) and the turn-to-turn agreement are reported."""
    dev = data["extra"]["spline_deviation"]
    out = [stored.row(f"spline vs helix, {dev['points_per_turn']} points per turn",
                      gate=f"within {DEV_LIMIT:.1%} of d", ok=dev["max_over_d"] <= DEV_LIMIT,
                      value=f"{dev['max_over_d']:.2e} d")]
    rich = analyse(data["levels"])
    for re_ in RES:
        r = rich.get(str(re_))
        if r is not None:
            out.append(stored.row(f"Re {re_}: f (n_arc {', '.join(map(str, LEVELS))})", rich=r,
                                  gate="converging",
                                  ok=r["status"] == "converging",
                                  value=f"GCI {r['gci_fine']:.2%}" if r["gci_fine"] is not None
                                  else r["status"], note=r["note"]))
        rows = [lv for lv in data["levels"] if lv["re"] == re_ and lv["n_arc"] in LEVELS]
        if rows:
            lv = max(rows, key=lambda x: x["n_arc"])
            out.append(stored.row(f"Re {re_}: f (n_arc {lv['n_arc']})",
                                  gate=f"within {F_LIMIT:.0%} of Ito",
                                  ok=abs(lv["f_err_ito"]) <= F_LIMIT,
                                  value=f"{lv['f_err_ito']:+.2%}",
                                  note=f"turns 3→4 vs 2→3: {lv['turn_agreement']:+.2%}"))
    return out


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.strip().split("\n\n")[0])
    ap.add_argument("--res", nargs="+", type=int, default=list(RES),
                    help='Reynolds numbers to run (default: %(default)s)')
    ap.add_argument("--levels", nargs="+", type=int, default=list(LEVELS),
                    help="meshes, by n_arc, the cells around a quarter of the tube (default: %(default)s; 24 starts from 16's mapped result)")
    ap.add_argument("--work", type=Path, default=HERE / "work",
                    help="folder for each level's directory (default: validation/helical_pipe/work/, not committed); a level's directory is deleted once its results are stored, unless --keep-work")
    ap.add_argument("--np", type=int, default=1, dest="n_proc",
                    help="MPI processes per solve (check other runs first, CLAUDE.md)")
    stored.add_arguments(ap, HERE)
    stored.add_openfoam_argument(ap, V2406)
    args = ap.parse_args(argv)
    set_runner(args.openfoam)
    store = stored.Store(args.json, "helical_pipe")
    store.put_extra("reference", "De Amicis et al. (2014), the SIET coil; Ito (1959) as their eq. (2)")
    store.put_extra("spline_deviation", spline_deviation())
    for re_ in args.res:
        for n_arc in args.levels:
            r = drv_.run_level(_self(), store, f"re{re_}_n{n_arc}", args.work, args.keep_work,
                               n_proc=args.n_proc)
            print(table([r]), flush=True)
    rich = analyse(store.levels())
    store.put_extra("richardson_f", rich)
    print(table(store.levels()), flush=True)
    return rich


# --- volunteer runs (validation/volunteer.py; decision 0044) -----------------
# The tool calls prepare, run and collect as the stages (tools/driver.py),
# with a run directory *d*: the level's case in d/case, a mapped level's
# source in d/source until it is mapped.

def _parse(level: str) -> tuple[int, int]:
    """(Re, n_arc) of a level name such as ``re3000_n24``."""
    m = re.fullmatch(r"re(\d+)_n(\d+)", level)
    if not m or int(m[1]) not in RES or int(m[2]) not in LAYERS_PER_TURN:
        raise ValueError(f"helical_pipe has no level {level!r}: re<{'|'.join(map(str, RES))}>"
                         f"_n<{'|'.join(map(str, LAYERS_PER_TURN))}>")
    return int(m[1]), int(m[2])


def check_level(level: str) -> None:
    """Raise ``ValueError`` unless this driver can build *level* (the
    tool asks before anything else: no gmsh, no OpenFOAM)."""
    _parse(level)


def solve_s(level: str, d: Path) -> float | None:
    """The run's solver time (task 0175): the level's chunks, plus a mapped
    start's, which ``source.json`` keeps (its directory is deleted)."""
    _parse(level)
    own = foam_.clock(Path(d) / foam_.CASE)
    src = Path(d) / "source.json"
    before = json.loads(src.read_text(encoding="utf-8")).get("solve_s") if src.exists() else None
    return None if own is None and before is None else (own or 0.0) + (before or 0.0)


def recompute(values: dict) -> dict:
    """What a level's stored numbers must equal, recomputed from its turn
    means and counts (``check`` compares them)."""
    fr = {k: values[k] for k in ("turn_mean_p", "u_bulk_per_turn")}
    ub = [0.5 * (a + b) for a, b in zip(fr["u_bulk_per_turn"], fr["u_bulk_per_turn"][1:])]
    f = [(a - b) * D / (L_TURN * 0.5 * u ** 2)
         for a, b, u in zip(fr["turn_mean_p"], fr["turn_mean_p"][1:], ub)]
    fr.update(u_bulk_per_pair=ub, f_per_pair=f)
    n_arc = values["n_arc"]
    return {"cells": assembly(n_arc).cell_count(), "layers_per_turn": LAYERS_PER_TURN[n_arc],
            "area_ratio": area_ratio(n_arc), "u_bulk_per_pair": ub, "f_per_pair": f,
            **derived(values["re"], fr)}


if __name__ == "__main__":
    main()

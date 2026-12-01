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
Laminar flow through a 90° square-duct bend against the LDV measurements of
Taylor, Whitelaw & Yianneskis (1981), Re 790 (decision 0012, V3; task 0072).

    python3 validation/square_bend/run.py               # k = 1, 2, 3
    python3 validation/square_bend/run.py --levels 1 --np 4

**The rig** (NASA CR-3367, figs. 1–2): a 40 mm square duct, a 90° bend of
inner radius 72 mm and outer 112 mm (mean 92 mm, radius ratio 2.3), 0.3 m
(7.5 D_h) of straight duct from the contraction to the bend, and 2 m
downstream.  Bulk velocity V_c = 0.0198 m/s; Re = V_c D_h / ν = 790.

**The model.**  A plug inlet upstream of the bend, at the distance whose
developing profile best matches the measured one at X_H = −0.50
(:func:`match_inlet`, in a straight duct at k = 2; the task's "developed
inlet matched to the measured upstream profile").  The rig's own length,
7.5 D_h from the contraction, gives profiles that are too flat: the
boundary layers start inside the honeycomb and contraction.
10 D_h downstream to a zero-pressure outlet.  hexmesh's H section
(``layout="h"``, decision 0036) graded to the walls (``first_cell``).
Laminar steady ``simpleFoam``.

**The stages** (task 0213, on 0198's): ``mesh.py`` (``mesh/mesh.msh``,
``mesh.json``), ``openfoam.py`` (setup, run, extract: ``case/``,
``samples/``, ``solver.json``), ``quantities.py`` (evaluate, plot:
``level.json``, ``plots/stations.png``), ``problem.json``.  The matched
inlet's length is the level ``inlet_k2``'s result, stored as the
``inlet`` extra; the matched levels take it.  One level:
``python3 -m validation run square_bend --level rig_k1``.

**The comparison** (``data/taylor_1981_table1.csv``, Table I transcribed
from the report's page images): U/V_c at every measured point of the 8
stations, interpolated from the cell centres (linear, in 3-D), and the
RMS difference per station; V/V_c where measured; the gapwise position of
the peak U on the symmetry plane.  Levels k = 1, 2, 3 (ratios 2 and 1.5):
GCI on the peak U on the symmetry plane at θ = 60° and 77.5°.

OpenFOAM v2406 in Docker by default.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hexmesh.study.openfoam import V2406                       # noqa: E402


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


conv = _load("convergence", ROOT / "validation/tools/convergence.py")   # richardson() (0089)
stored = _load("stored", ROOT / "validation/tools/results.py")          # results.json (0093)
house = _load("housekeeping", ROOT / "validation/tools/housekeeping.py")
st = _load("stages", ROOT / "validation/tools/stages.py")
drv_ = _load("driver", ROOT / "validation/tools/driver.py")             # the interface (0213)
mesh_ = _load("square_bend_mesh", HERE / "mesh.py")
foam_ = _load("square_bend_openfoam", HERE / "openfoam.py")
qty = _load("square_bend_quantities", HERE / "quantities.py")

D, H, R_I, R_O, R_MEAN, L_UP, L_DOWN = (mesh_.D, mesh_.H, mesh_.R_I, mesh_.R_O, mesh_.R_MEAN,
                                        mesh_.L_UP, mesh_.L_DOWN)
N, FIRST_CELL, AXIAL, LEVELS = mesh_.N, mesh_.FIRST_CELL, mesh_.AXIAL, mesh_.LEVELS
MATCH_LENGTH, INLET_K = mesh_.MATCH_LENGTH, mesh_.INLET_K
assembly, inlet_assembly, meshes = mesh_.assembly, mesh_.inlet_assembly, mesh_.meshes
V_C, DATA, MATCH_STATION = qty.V_C, qty.DATA, qty.MATCH_STATION
station_frame, read_data, station_points, grid_flux = (qty.station_frame, qty.read_data,
                                                       qty.station_points, qty.grid_flux)
PROBLEM = qty.PROBLEM
#: the stations whose peak U on the symmetry plane gets a GCI
GCI_STATIONS = ("theta=60", "theta=77.5")


# --- the driver interface (validation/tools/driver.py, task 0213) ------------------

CASE = "square_bend"


def _matched(l_up: float) -> dict:
    return {f"matched_k{k}": {"level": f"matched_k{k}", "kind": "bend", "inlet": "matched",
                              "k": k, "l_up": l_up} for k in LEVELS}


def _levels() -> dict:
    """The inlet level, the rig's, and the matched ones once the inlet
    level's result is stored (``results.json``'s ``inlet`` extra)."""
    out = {f"inlet_k{INLET_K}": {"level": f"inlet_k{INLET_K}", "kind": "inlet", "k": INLET_K}}
    try:
        match = json.loads((HERE / "results.json").read_text(encoding="utf-8"))["extra"]["inlet"]
        out.update(_matched(match["l_up"]))
    except (OSError, KeyError):
        pass
    out.update({f"rig_k{k}": {"level": f"rig_k{k}", "kind": "bend", "inlet": "rig", "k": k,
                              "l_up": L_UP} for k in LEVELS})
    return out


LEVEL_ARGS = _levels()
#: ``python3 -m validation run square_bend --level L`` reproduces the
#: stored level when these are within these tolerances, relative to the
#: stored value (stored at full precision on v2406)
REPRODUCE: dict[str, float] = {}
MSH = mesh_.MSH
FILES = {
    "mesh": ((), (MSH, "mesh.json")),
    "setup": ((MSH, "mesh.json"), ("case/", "setup.json")),
    "run": (("case/",), (foam_.LOG,)),
    "extract": (("case/", foam_.LOG, "setup.json"), ("samples/", "solver.json")),
    "evaluate": (("samples/", "mesh.json"), ("level.json",)),
    "plot": (("samples/", "level.json"), ("plots/stations.png",)),
}
OPTIONAL = {"evaluate": ("solver.json",)}
_OF = st.code(HERE / "openfoam.py", ROOT / "validation/poiseuille/openfoam.py",
              ROOT / "hexmesh/study/openfoam.py", HERE / "problem.json")
_QTY = st.code(HERE / "quantities.py", HERE / "problem.json", DATA)
SOURCES = {"mesh": st.code(HERE / "mesh.py", ROOT / "hexmesh"), "setup": _OF, "run": _OF,
           "extract": (*_OF, *_QTY),      # the points, and the sampling
           "evaluate": _QTY, "plot": _QTY}


def _self():
    """This driver as the interface's functions take it."""
    import types
    return types.SimpleNamespace(**globals())


def mesh(lv) -> None:
    mesh_.mesh(lv.dir, lv.args["kind"], lv.args["k"], lv.args.get("l_up"))


def setup(lv) -> None:
    foam_.setup(lv.dir, PROBLEM, house.remove)


def run(lv) -> None:
    foam_.run(lv.dir, lv.n_proc, house.remove)


def extract(lv) -> None:
    sets = None if lv.args["kind"] == "inlet" else qty.point_sets()
    foam_.extract(lv.dir, PROBLEM, sets, qty.sample, st.write_samples)


def evaluate(lv) -> None:
    qty.evaluate(lv.dir, lv.args, st.read_samples)


def plot(lv) -> None:
    qty.plot(lv.dir, lv.args, st.read_samples)


# --- analysis -----------------------------------------------------------------

# The inlets (task 0072, design answer to Q3): the plug matched to
# X_H = -0.50 alone is gated, from X_H = -0.25 on (X_H = -0.50 is its
# calibration station, reported); the rig's plug at 7.5 D_h is a reported
# sensitivity.
INLETS = ("matched", "rig")
GATED_INLET = "matched"


def analyse(levels: list[dict], inlet: str = "rig") -> dict:
    rows = sorted((r for r in levels if r["inlet"] == inlet), key=lambda r: r["k"])
    out = {}
    if [r["k"] for r in rows] == list(LEVELS):
        ks = [r["k"] for r in rows]
        for st in GCI_STATIONS:
            vals = [r["stations"][st]["peak_u_symmetry"] for r in rows]
            out[st] = conv.richardson(*vals, r21=ks[2] / ks[1], r32=ks[1] / ks[0])
    return out


def table(row: dict) -> str:
    lines = [f"k = {row['k']} ({row['cells']} cells)", "",
             "| station | U RMS diff / V_c | max | flux-matched RMS | V RMS diff | "
             "peak g measured | computed |", "|---|---|---|---|---|---|---|"]
    for st, s in row["stations"].items():
        v = f"{s['v_rms_diff']:.3f}" if s["v_rms_diff"] is not None else "—"
        fm = s["u_rms_diff_flux_matched"]
        fm = f"{fm:.3f}" if fm is not None else "—"
        lines.append(f"| {st} | {s['u_rms_diff']:.3f} | {s['u_max_abs_diff']:.3f} | {fm} | {v} | "
                     f"{s['peak_gap_measured']:.1f} | {s['peak_gap_computed']:.1f} |")
    return "\n".join(lines)


def recheck(data: dict) -> list[dict]:
    """The gates from ``results.json`` (task 0072, design answers Q1-Q3),
    on the matched inlet: the peak U's mesh convergence at GCI_STATIONS,
    and at the finest level the peak's gapwise position on the symmetry
    plane at every station from X_H = -0.25 on, which carries its outward
    shift through the bend.  Reported: the calibration station
    (MATCH_STATION), the U/V_c RMS against the measurements (5 %), and
    the rig inlet's same checks."""
    out = []
    for inlet in INLETS:
        gated = inlet == GATED_INLET
        for st, r in analyse(data["levels"], inlet).items():
            out.append(stored.row(f"{inlet} inlet: peak U/V_c on the symmetry plane, {st} "
                                  "(k = 1, 2, 3)", rich=r,
                                  gate="converging, as measured" if gated else None,
                                  ok=r["status"] == "converging" if gated else None,
                                  value=f"GCI {r['gci_fine']:.2%}" if r["gci_fine"] is not None
                                  else r["status"], note=r["note"]))
        fine = max(stored.series(data, inlet=inlet), key=lambda r: r["k"])
        for st, s in fine["stations"].items():
            g = gated and st != MATCH_STATION
            hit = s["peak_gap_computed"] == s["peak_gap_measured"]
            out.append(stored.row(f"{inlet} inlet, {st}: peak position on the symmetry plane "
                                  f"(k = {fine['k']})",
                                  gate="at the measured gapwise point" if g else None,
                                  ok=hit if g else None,
                                  value=f"g = {s['peak_gap_computed']:.1f} "
                                        f"(measured {s['peak_gap_measured']:.1f})",
                                  note="" if g else ("calibration station" if gated else
                                                     "sensitivity: " + ("at" if hit else "off")
                                                     + " the measured point")))
        for st, s in fine["stations"].items():
            out.append(stored.row(f"{inlet} inlet, {st}: U/V_c RMS difference (k = {fine['k']})",
                                  value=f"{s['u_rms_diff']:.3f}",
                                  note="5 % comparison: " +
                                       ("within" if s["u_rms_diff"] <= 0.05 else "missed")))
    return out


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.strip().split("\n\n")[0])
    ap.add_argument("--levels", nargs="+", type=int, default=list(LEVELS),
                    help="refinement levels k to run: k multiplies the coarsest mesh's cells along each refined direction (default: %(default)s)")
    ap.add_argument("--inlets", nargs="+", choices=INLETS, default=list(INLETS),
                    help="where the uniform inlet starts: 'matched', 12.6 hydraulic diameters before the bend, the length that best matches the measured profile (the gated run); 'rig', at the rig's contraction exit, 7.5 diameters before (a sensitivity check) (default: both)")
    ap.add_argument("--work", type=Path, default=HERE / "work",
                    help="folder for each level's OpenFOAM case (default: validation/square_bend/work/, not committed); a level's case is deleted once its results are stored, unless --keep-work")
    ap.add_argument("--np", type=int, default=1, dest="n_proc",
                    help="MPI processes per solve (check other runs first, CLAUDE.md)")
    stored.add_arguments(ap, HERE)
    stored.add_openfoam_argument(ap, V2406)
    args = ap.parse_args(argv)
    from hexmesh.study.openfoam import set_runner
    set_runner(args.openfoam)
    store = stored.Store(args.json, "square_bend")
    store.put_extra("reference", "Taylor, Whitelaw & Yianneskis (1981), NASA CR-3367, Table I")
    match = store.data["extra"].get("inlet")
    if match is None:
        d = args.work / f"inlet_k{INLET_K}"
        drv_.run_stages(_self(), f"inlet_k{INLET_K}", d, n_proc=args.n_proc)
        match = drv_.values(d)
        store.put_extra("inlet", match)
        if not args.keep_work:
            stored.remove_work(d)
        LEVEL_ARGS.update(_matched(match["l_up"]))
    print(f"matched inlet: plug {match['l_up'] / D:.2f} D_h upstream of the bend (to "
          f"{MATCH_STATION}: RMS {match['rms_at_x_star']:.3f})", flush=True)
    for inlet in args.inlets:
        for k in args.levels:
            r = drv_.run_level(_self(), store, f"{inlet}_k{k}", args.work, args.keep_work,
                               n_proc=args.n_proc)
            print(f"{inlet} inlet, " + table(r), flush=True)
    rich = {inlet: analyse(store.levels(), inlet) for inlet in INLETS}
    store.put_extra("richardson_peak_u", rich)
    return rich


if __name__ == "__main__":
    main()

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
Loss coefficients of an equal-diameter 90° tee, RANS k-ω SST (decision
0042 criterion 4, task 0162), against Štigler, Klas & Šperka (2014).

    python3 validation/junction_loss/run.py --points div_a:0.6 --levels 1 2 3 --np 3
    python3 validation/junction_loss/run.py                 # every point, the default level

or one level: ``python3 -m validation run junction_loss --level div_a_q0.6_k1``.

**Network.**  An equal `Tee` (D = 0.1 m), each branch a `Straight` 25 D
long from the tee, as in the paper's CFD.  The paper's branch labels:
`a` is the inlet port (`fluid_inlet`), `b` the main outlet (`fluid_b`),
`c` the branch (`fluid_c`); γ = 90°.

**Configurations** (their figure 3), at flow-rate ratio q:
- Div a: in at a, out at b and c; q = Q_c / Q_a.
- Com a: in at b and c, out at a; q = Q_c / Q_a.
- Div c: in at c, out at a and b; q = Q_a / Q_c.
- Com c: in at a and b, out at c; q = Q_a / Q_c.

The branch carrying the total flow (a, or c) has U = 1 m/s and
Re = 10⁵ (the paper gives none; task 0162 step 1).  The other two
branches share it by q.  One branch is a pressure outlet (p = 0), and the
others have fixed flow rates (`flowRateInletVelocity`,
`flowRateOutletVelocity`).  Inlets are uniform, with 5 % intensity, as
in the paper's CFD (velocity inlets, 25 D to develop).

**Model.**  k-ω SST with Spalding's wall function
(`nutUSpaldingWallFunction`), task 0049's gated wall-function variant.
At Re 10⁵, a wall-resolved mesh along 75 D of pipe would cost many times
the cells.  Steady `simpleFoam`, 8000 iterations, the coefficients the
mean over the last 2400; the fixed-wall family's gates are on its
time-accurate levels (task 0186).

**Coefficients** (their eqs. 5, 8, 15, 16): ``quantities.py``.  The
static pressure of each branch, area-averaged per axial cell layer, is
carried back to the centre along a straight line through the stations
10-18 D from it, as the paper does for its CFD (§3).  The experiment's
way, the developed McKeon gradient, is reported beside it
(``xi_PG_mckeon``, ``xi_MGb_mckeon``), never gated.

Run as stages (task 0213, on 0198's):

========  ==================  ===============================================
stage     code                writes
========  ==================  ===============================================
mesh      ``mesh.py``         ``mesh/tee.msh`` (``mesh/precursor.msh``),
                              ``mesh/meshes.json``, ``mesh.json``
setup     ``openfoam.py``     ``tee/`` (``precursor/``), ``setup.json``
run       ``openfoam.py``     ``run.json`` (a time-accurate level's chunks
                              in ``transient/``, resumable, and its slice
                              beside the level, ``<level>_midplane.vtp``)
extract   ``openfoam.py``     ``samples/{ports,layers,layers_mean,zones,
                              stations,precursor}.csv``, ``solver.json``
evaluate  ``quantities.py``   ``level.json``
plot      ``quantities.py``   ``plots/layers.png``
========  ==================  ===============================================

Levels: ``<config>_q<q>_k<k>`` (refined(k), steady), ``fixed_…`` (the
fixed-wall family, steady) and ``transient_fixed_…`` (time-accurate, task
0186), at every configuration and q, k = 1, 2, 3; the studies at the
convergence points (``*_rke``, ``*_rke_nutk``, ``*_transient``) and the
Reynolds check (``*_re5e4``, ``*_re2e5``).  ``--cycle-check`` runs task
0186's checks on a kept time-accurate level, stored as extras.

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

from hexmesh.study import openfoam as of                         # noqa: E402


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


conv = _load("convergence", "validation/tools/convergence.py")     # richardson() (task 0089)
stored = _load("stored", "validation/tools/results.py")             # results.json (task 0093)
st = _load("stages", "validation/tools/stages.py")
drv_ = _load("driver", "validation/tools/driver.py")               # the interface (task 0213)
qty = _load("junction_loss_quantities", "validation/junction_loss/quantities.py")
mesh_ = _load("junction_loss_mesh", "validation/junction_loss/mesh.py")
foam_ = _load("junction_loss_openfoam", "validation/junction_loss/openfoam.py")

# --- re-exported: the names tools and tests take from this driver ------------------
R, D, U_TOTAL, RE, GAMMA, STATIONS = qty.R, qty.D, qty.U_TOTAL, qty.RE, qty.GAMMA, qty.STATIONS
CONFIGS, LABEL, QS, PATCH, F_GATE = qty.CONFIGS, qty.LABEL, qty.QS, qty.PATCH, qty.F_GATE
BRANCH, N_ARC, N_LAYERS, WALL_YPLUS, GROWTH_MAX = (mesh_.BRANCH, mesh_.N_ARC, mesh_.N_LAYERS,
                                                   mesh_.WALL_YPLUS, mesh_.GROWTH_MAX)
LEVELS, DEFAULT_LEVEL, REFINED, FIXED, FIXED_YPLUS = (mesh_.LEVELS, mesh_.DEFAULT_LEVEL,
                                                      mesh_.REFINED, mesh_.FIXED, mesh_.FIXED_YPLUS)
nu, mckeon, first_cell, wall_ring, fixed_spec = (mesh_.nu, mesh_.mckeon, mesh_.first_cell,
                                                 mesh_.wall_ring, mesh_.fixed_spec)
assembly, precursor, meshes, point_name = (mesh_.assembly, mesh_.precursor, mesh_.meshes,
                                           mesh_.point_name)
TA_STEADY, TA_SAVE, TA_CO = foam_.TA_STEADY, foam_.TA_SAVE, qty.TA_CO
TA_CHUNK, TA_SETTLE, TA_MEAN_TOL, TA_MAX = qty.TA_CHUNK, qty.TA_SETTLE, qty.TA_MEAN_TOL, qty.TA_MAX
MODELS, NUT_WALL = foam_.MODELS, foam_.NUT_WALL
save_interval, capped_end, clock_used, chunk_rate = (foam_.save_interval, foam_.capped_end,
                                                     foam_.clock_used, foam_.chunk_rate)
_times, _ta_chunk, chunk_record = foam_._times, foam_._ta_chunk, foam_.chunk_record
ta_stop, ta_batches, ta_cycle = qty.ta_stop, qty.ta_batches, qty.ta_cycle
flow_through, cycle_check = qty.flow_through, foam_.cycle_check

FIXED_LEVELS = (1, 2)     # here; k = 3 is the volunteer card's (task 0168)
FIXED_POINT = "div_a:0.6"
CONVERGENCE_POINTS = ("div_a:0.6", "com_a:0.6")
RE_POINT, RE_CHECK = "div_a:0.6", (5e4, 2e5)

REFERENCE = HERE / "reference/stigler_2014.csv"


# --- the driver interface (validation/tools/driver.py, task 0213) ------------------

CASE = "junction_loss"


def level_args(config: str, q: float, k: int, re: float = RE, model: str = "sst",
               transient: bool = False, wall: str | None = None, family: str = REFINED,
               accurate: bool = False) -> dict:
    """A level's arguments, under its :func:`point_name`."""
    name = point_name(config, q, k, re, model, transient, wall, family, accurate)
    return {"level": name, "config": config, "q": q, "k": k, "re": re, "model": model,
            "transient": transient, "wall": wall, "family": family, "accurate": accurate}


def _point(spec: str) -> tuple[str, float]:
    config, q = spec.split(":")
    return config, float(q)


#: every configuration and q at k = 1, 2, 3: steady (refined(k) and the fixed
#: wall) and time-accurate (task 0186); the model and wall studies at the
#: convergence points (task 0162 Q3, Q4); the Reynolds check
LEVEL_ARGS = {a["level"]: a for a in (
    *(level_args(c, q, k, family=fam) for c in CONFIGS for q in QS for k in LEVELS
      for fam in (REFINED, FIXED)),
    *(level_args(c, q, k, family=FIXED, accurate=True) for c in CONFIGS for q in QS
      for k in LEVELS),
    *(level_args(*_point(p), k, **kw) for p in CONVERGENCE_POINTS for k in LEVELS
      for kw in ({"model": "rke"}, {"model": "rke", "wall": "nutk"}, {"transient": True})),
    *(level_args(*_point(RE_POINT), k, re) for k in LEVELS for re in RE_CHECK))}
#: ``python3 -m validation run junction_loss --level L`` reproduces the stored
#: level when these are within these relative tolerances (stored at full
#: precision on v2406)
REPRODUCE = {"xi_PG": 1e-6, "xi_MGb": 1e-6}
#: the levels the gates are judged on (``compare`` judges them on the user's
#: alone): the refined SST series at the convergence point, whose finest
#: level carries the measured gates, and the fixed-wall family's
#: time-accurate level (its precursor's f).  The *_rke levels and the
#: steady fixed-wall level are comparisons and records, not gated
GATE_LEVELS = ("div_a_q0.6_k1", "div_a_q0.6_k2", "div_a_q0.6_k3",
               "transient_fixed_div_a_q0.6_k1")
#: each level's values ``compare`` shows beside ours
LEVEL_ERRORS = ("xi_PG", "xi_MGb", "flow.re_err_signed")
MSH = mesh_.MSH
_SAMPLES = tuple(f"samples/{s}.csv" for s in qty.PROBLEM["samples"])
FILES = {
    "mesh": ((), (MSH, mesh_.MESHES, "mesh.json")),
    "setup": ((mesh_.MESHES, MSH), ("setup.json",)),
    "run": (("setup.json",), ("run.json",)),
    "extract": (("setup.json", "run.json"), (*_SAMPLES, "solver.json")),
    "evaluate": ((*_SAMPLES, mesh_.MESHES), ("level.json",)),
    "plot": (("level.json", "samples/layers_mean.csv"), ("plots/layers.png",)),
}
#: evaluate's optional file: our solver's facts (checkMesh, the run's
#: record, the wall's y⁺), which a user of another solver needn't write
OPTIONAL = {"evaluate": ("solver.json",)}
_QTY = st.code(HERE / "quantities.py", HERE / "problem.json")
_OF = st.code(HERE / "openfoam.py", HERE / "mesh.py", ROOT / "hexmesh/study/openfoam.py",
              ROOT / "validation/tools/march.py", ROOT / "validation/tools/housekeeping.py",
              ROOT / "validation/turbulent_pipe/openfoam.py",
              ROOT / "validation/turbulent_pipe/mesh.py", *_QTY)
SOURCES = {"mesh": st.code(HERE / "mesh.py", ROOT / "validation/turbulent_pipe/mesh.py",
                           *_QTY, ROOT / "hexmesh"),
           "setup": _OF, "run": _OF, "extract": _OF, "evaluate": _QTY, "plot": _QTY}
#: ``--max-hours`` for a time-accurate level's run stage (main sets it; not a
#: level argument: a capped run is the same level, stopped early)
MAX_HOURS: float | None = None


def _self():
    """This driver as the interface's functions take it."""
    import types
    return types.SimpleNamespace(**globals())


def mesh(lv) -> None:
    mesh_.mesh(lv.dir, lv.args)


def setup(lv) -> None:
    foam_.setup(lv.dir, lv.args)


def run(lv) -> None:
    foam_.run(lv.dir, lv.args, lv.n_proc, MAX_HOURS)


def extract(lv) -> None:
    foam_.extract(lv.dir, lv.args, st.write_samples)


def evaluate(lv) -> None:
    qty.evaluate(lv.dir, lv.args, st.read_samples, stored._finite, f_ref=mesh_.tpm.mckeon)


def plot(lv) -> None:
    qty.plot(lv.dir, st.read_samples)


#: the level ``compare`` and ``bundle`` take by default: the gated point's
#: finest steady level
COMPARE_LEVEL = "div_a_q0.6_k3"


# --- the reference and the gates ---------------------------------------------------

def measured() -> list[dict]:
    """reference/stigler_2014.csv's rows: the measured coefficients, their
    uncertainty and the paper's own CFD."""
    rows = []
    for line in REFERENCE.read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or line.startswith("figure,"):
            continue
        f = line.split(",")
        rows.append({"config": f[1].lower().replace(" ", "_"), "coefficient": f[2],
                     "gamma": float(f[3]), "q": float(f[4]), "measured": float(f[5]),
                     "u": float(f[6]), "cfd": float(f[7])})
    return rows


def reference(args: dict) -> tuple[list[str], list[list]]:
    """The measured points of the level's configuration at 90°, for the
    bundle."""
    rows = [r for r in measured() if r["gamma"] == GAMMA and r["config"] == args["config"]]
    return (["coefficient", "q", "measured", "u", "their_cfd"],
            [[r["coefficient"], r["q"], r["measured"], r["u"], r["cfd"]] for r in rows])


#: the largest |CFD − measured| of the paper's own CFD per configuration and
#: coefficient at 90° (reference/stigler_2014.csv; task 0162 Q2)
def tolerances(rows: list[dict]) -> dict:
    t = {}
    for r in rows:
        if r["gamma"] == GAMMA:
            key = (r["config"], r["coefficient"])
            t[key] = max(t.get(key, 0.0), abs(r["cfd"] - r["measured"]))
    return t


def _steady(level: dict) -> bool:
    """A steady level: the gated kind (a transient one is only reported)."""
    return level.get("solver", "simpleFoam") == "simpleFoam"


def _family(level: dict) -> str:
    return level.get("family", REFINED)


def recheck(data: dict) -> list[dict]:
    """Every gated value (task 0162, Q2): within u_measured + T of the
    measurement at the finest level that ran; the pass count per curve;
    Richardson / GCI at the convergence points."""
    rows, out = measured(), []
    tol = tolerances(rows)
    levels = data["levels"]
    gated: dict = {}                    # the levels a gate judges: their realised Re
    for config in CONFIGS:
        for coef in ("xi_PG", "xi_MGb"):
            n_pass = n = 0
            for r in (r for r in rows if r["gamma"] == GAMMA and r["config"] == config
                      and r["coefficient"] == coef):
                got = [lv for lv in levels if lv["config"] == config and lv["re"] == RE
                       and lv.get("model", "sst") == "sst" and _steady(lv)
                       and _family(lv) == REFINED and abs(lv["q"] - r["q"]) < 1e-9]
                if not got:
                    continue
                lv = max(got, key=lambda x: x["k"])
                gated.setdefault(lv["name"], lv)
                lim = r["u"] + tol[(config, coef)]
                ok = abs(lv[coef] - r["measured"]) <= lim
                n += 1
                n_pass += ok
                out.append(stored.row(f"{LABEL[config]} {coef} q {r['q']:.1f} (k = {lv['k']})",
                                      gate=f"within {lim:.3f} of {r['measured']:.3f}", ok=ok,
                                      value=f"{lv[coef]:.3f}",
                                      note=f"their CFD {r['cfd']:.3f}"))
            if n:
                out.append(stored.row(f"{LABEL[config]} {coef}: points passing",
                                      value=f"{n_pass} of {n}"))
    out += fixed_rows(levels, rows, tol,
                      next(iter(data.get("extra", {}).get("cycle_check", {}).values()), {}),
                      gated)
    out += [re_row(lv) for lv in gated.values()]
    for name, rich in data.get("extra", {}).get("richardson", {}).items():
        for coef in ("xi_PG", "xi_MGb"):
            r = rich[coef]
            note = f"GCI {r['gci_fine']:.3f}" if r["status"] == "converging" else r["note"]
            out.append(stored.row(f"{name} {coef} (k = {', '.join(map(str, LEVELS))})",
                                  rich=r, gate="converging", ok=r["status"] == "converging",
                                  note=note))
    return out


#: gated in the fixed-wall family (design answer Q4, the user, 2026-11-29):
#: ξ_PG's time mean moves with Δt at level 1, so it is reported with that
#: range (``extra.cycle_check``), not gated
FIXED_GATED = ("xi_MGb",)


def dt_range(checks: dict) -> str:
    """ξ_PG's level-1 means per Courant number and ddtCorr, from the stored
    checks, the pressure-outlet ones left out (they ran at another split)."""
    runs = [v for v in checks.values() if isinstance(v, dict) and "run" in v
            and not v.get("pressure_outlet")]
    if not runs:
        return ""
    ref = runs[0]["reference"]["xi_PG"]["mean"]
    parts = [f"{ref:.3f} (Co {runs[0]['reference_co']:g})"]
    on = lambda v: v.get("ddt_corr", True)          # the first check predates the key
    parts += [f"{v['run']['xi_PG']['mean']:.3f} (Co {v['co']:g}"
              + ("" if on(v) else ", ddtCorr off") + ")"
              for v in sorted(runs, key=lambda v: (not on(v), -v["co"]))]
    return "k = 1 by Δt: " + ", ".join(parts)


def re_row(lv: dict) -> dict:
    """Level *lv*'s realised Re, gated within RE_LIMIT (decision 0063):
    from its record, or for a level stored before, the imposed flow."""
    fl = lv.get("flow") or qty.realised(CONFIGS[lv["config"]][0], lv["re"])
    return stored.row(f"realised Re ({lv['name']})",
                      gate=f"within {qty.RE_LIMIT:.0%} of {lv['re']:g} (decision 0063)",
                      ok=abs(fl["re_err_signed"]) <= qty.RE_LIMIT,
                      value=f"{fl['re']:.0f} ({fl['re_err_signed']:+.2%})",
                      note=f"from {fl['from']}")


def fixed_rows(levels: list[dict], rows: list[dict], tol: dict,
               checks: dict | None = None, gated: dict | None = None) -> list[dict]:
    """The fixed-wall family at FIXED_POINT (task 0186): its precursor's f
    per level (task 0049's gate), its coefficients against 0162's limits at
    its finest level, and their change between levels.  No GCI until a
    third level (the volunteer card's) is merged."""
    config, q = FIXED_POINT.split(":")
    q = float(q)
    fam = [lv for lv in levels if _family(lv) == FIXED and lv["config"] == config
           and abs(lv["q"] - q) < 1e-9 and lv["re"] == RE]
    # one method for every level, the time mean (task 0186 Q1); the steady
    # plateaus and level 1's run under 0050 Q5's stop stay as records
    accurate = [lv for lv in fam if lv.get("method") == "time_mean"]
    fam = sorted(accurate or fam, key=lambda r: r["k"])
    out = []
    for lv in fam:
        pre = lv.get("precursor")
        if pre:
            out.append(stored.row(f"fixed wall k = {lv['k']}: precursor f against McKeon",
                                  gate=f"within {F_GATE:.0%}", ok=pre["f_ok"],
                                  value=f"{pre['f_err_mckeon']:+.2%}",
                                  note=f"wall cell y+ {pre['yplus_first_mean']:.1f}"))
    if not fam:
        return out
    top = fam[-1]
    for coef in ("xi_PG", "xi_MGb"):
        for r in rows:
            if (r["gamma"] == GAMMA and r["config"] == config and r["coefficient"] == coef
                    and abs(r["q"] - q) < 1e-9):
                lim = r["u"] + tol[(config, coef)]
                name = f"{LABEL[config]} {coef} q {q:.1f} (fixed wall, k = {top['k']})"
                unc = top.get("time_mean", {}).get(coef, {}).get("uncertainty")
                note = (f"time mean ± {unc:.4f} (batch means); " if unc is not None
                        else "")
                if coef not in FIXED_GATED:
                    out.append(stored.row(name, value=f"{top[coef]:.3f}",
                                          note=note + "not gated: its time mean moves with "
                                          "Δt (task 0186 Q4); " + dt_range(checks or {})))
                    continue
                if top["k"] < FIXED_LEVELS[-1]:          # judged at level 2 (task 0186)
                    out.append(stored.row(name, value=f"{top[coef]:.3f}",
                                          note=note + f"gated at k = {FIXED_LEVELS[-1]}"))
                    continue
                if gated is not None:
                    gated.setdefault(top["name"], top)
                out.append(stored.row(
                    name, gate=f"within {lim:.3f} of {r['measured']:.3f}",
                    ok=abs(top[coef] - r["measured"]) <= lim, value=f"{top[coef]:.3f}",
                    note=note + f"k = {top['k']} isn't the family's finest planned level"))
        if len(fam) > 1:
            a, b = fam[-2], fam[-1]
            out.append(stored.row(f"{LABEL[config]} {coef} q {q:.1f} (fixed wall): change "
                                  f"k = {a['k']} → {b['k']}",
                                  value=f"{b[coef] - a[coef]:+.4f}",
                                  note=f"{(b[coef] - a[coef]) / a[coef]:+.1%}"))
    return out


def analyse(levels: list[dict]) -> dict:
    """Richardson / GCI of both coefficients at the convergence points."""
    out = {}
    for spec in CONVERGENCE_POINTS:
        config, q = spec.split(":")
        rows = sorted((lv for lv in levels if lv["config"] == config and lv["re"] == RE
                       and lv.get("model", "sst") == "sst" and _steady(lv)
                       and _family(lv) == REFINED and abs(lv["q"] - float(q)) < 1e-9),
                      key=lambda r: r["k"])
        if [r["k"] for r in rows] != list(LEVELS):
            continue
        r21 = LEVELS[2] / LEVELS[1]
        r32 = LEVELS[1] / LEVELS[0]
        out[f"{LABEL[config]} q {float(q):.1f}"] = {
            coef: conv.richardson(*(r[coef] for r in rows), r21=r21, r32=r32, scale=1.0)
            for coef in ("xi_PG", "xi_MGb")}
    return out


def _parse_point(text: str) -> tuple[str, float]:
    config, q = text.split(":")
    if config not in CONFIGS:
        raise argparse.ArgumentTypeError(f"{config!r}: one of {list(CONFIGS)}")
    return config, float(q)


def main(argv=None) -> dict:
    global MAX_HOURS
    ap = argparse.ArgumentParser(description=__doc__.strip().split("\n\n")[0])
    ap.add_argument("--points", nargs="+", type=_parse_point, default=None,
                    help="config:q pairs, e.g. div_a:0.6 (default: every configuration at "
                         f"q = {', '.join(map(str, QS))})")
    ap.add_argument("--levels", nargs="+", type=int, default=[DEFAULT_LEVEL],
                    help="refined(k) levels (default %(default)s)")
    ap.add_argument("--re", type=float, default=RE,
                    help="the total branch's Reynolds number (default %(default)g)")
    ap.add_argument("--work", type=Path, default=HERE / "work",
                    help="folder for each level's stages (default: validation/junction_loss/work/, not committed); a level's folder is deleted once its results are stored, unless --keep-work")
    ap.add_argument("--wall", choices=sorted(NUT_WALL), default=None,
                    help="nut's wall function: spalding (nutUSpaldingWallFunction, the default "
                         "when steady) or nutk (nutkWallFunction, the default with --transient); "
                         "a level with the other one is named *_<wall>")
    ap.add_argument("--family", choices=(REFINED, FIXED), default=REFINED,
                    help="refined: refined(k) of k = 1, the wall cell split k ways (task 0162, "
                         f"the default); fixed_wall: the wall cell {FIXED_YPLUS} viscous units "
                         "high at every level, with the precursor's wall-function check "
                         "(task 0186); its levels are named fixed_*")
    ap.add_argument("--transient", action="store_true",
                    help="pimpleFoam from rest, as the paper's CFD (task 0162 Q3); never gated")
    ap.add_argument("--time-accurate", action="store_true",
                    help="the steady start, then pimpleFoam (SST, Spalding) with the convergence "
                         "stop on the time mean: both running means within "
                         f"{TA_MEAN_TOL:g} relative over a flow-through, at most {TA_MAX} "
                         "(task 0186); resumable; levels named transient_*")
    ap.add_argument("--max-hours", type=float, default=None,
                    help="with --time-accurate: cap the solver's clock time over every chunk "
                         "and restart; the last chunk is shortened to fit (task 0186)")
    ap.add_argument("--cycle-check", action="store_true",
                    help="with --time-accurate and one level: from that level's kept run "
                         "(--keep-work), Δt halved for 1.5 flow-throughs, its cycle against "
                         "the run's (task 0186 Q1); stored in results.json's extra")
    ap.add_argument("--co", type=float, default=TA_CO / 2,
                    help="--cycle-check's Courant number (default %(default)g)")
    ap.add_argument("--no-ddt-corr", action="store_true",
                    help="--cycle-check with PIMPLE's ddtCorr off (task 0186 Q2)")
    ap.add_argument("--pressure-outlet", choices=sorted(PATCH), default=None,
                    help="--cycle-check with this outlet branch a pressure outlet at the run's "
                         "time-mean pressure there, its flow measured (task 0186 Q3)")
    ap.add_argument("--np", type=int, default=1, dest="n_proc",
                    help="MPI processes per solve (check other runs first, CLAUDE.md)")
    ap.add_argument("--model", choices=sorted(MODELS), default="sst",
                    help="sst: k-ω SST, the gated model (default); rke: realizable k-ε, "
                         "for comparison with the paper's CFD (task 0162 step 4); "
                         "its levels are named *_rke and never gated")
    stored.add_arguments(ap, HERE)
    stored.add_openfoam_argument(ap, of.V2406)
    args = ap.parse_args(argv)
    if args.time_accurate and (args.transient or args.model != "sst" or args.wall):
        ap.error("--time-accurate runs SST with Spalding's wall: no --transient, --model, --wall")
    of.set_runner(args.openfoam)
    MAX_HOURS = args.max_hours
    store = stored.Store(args.json, "junction_loss")
    store.put_extra("references", {
        "coefficients": "Štigler, Klas & Šperka (2014), figures 5, 6, 9-12, 15, 16, "
                        "digitised (reference/stigler_2014.csv, CC-BY 2.0)",
        "friction": "the solution's own gradient (the paper's §3); McKeon, Zagarola & "
                    "Smits (2005) eq. 3.5 for the *_mckeon variant"})
    points = args.points or [(c, q) for c in CONFIGS for q in QS]
    if args.cycle_check:
        if not args.time_accurate or len(points) != 1 or len(args.levels) != 1:
            ap.error("--cycle-check takes --time-accurate, one point and one level")
        (config, q), k = points[0], args.levels[0]
        check = cycle_check(config, q, k, args.work, args.n_proc, args.re, args.co,
                            not args.no_ddt_corr, args.pressure_outlet)
        level = point_name(config, q, k, args.re, family=FIXED, accurate=True)
        checks = store.data["extra"].get("cycle_check", {})
        run_ = (f"co{args.co:g}" + ("_noddtcorr" if args.no_ddt_corr else "")
                + (f"_p{args.pressure_outlet}" if args.pressure_outlet else ""))
        old = checks.get(level, {})
        if "co" in old:                         # the first check, stored on its own
            old = {f"co{old['co']:g}": old}
        store.put_extra("cycle_check", {**checks, level: {**old, run_: check}})
        print(json.dumps({x: check[f"{x}_change"] for x in ("xi_PG", "xi_MGb")}))
        return check
    me = _self()
    for config, q in points:
        for k in args.levels:
            a = level_args(config, q, k, args.re, args.model, args.transient, args.wall,
                           args.family, args.time_accurate)
            LEVEL_ARGS.setdefault(a["level"], a)        # a study this driver doesn't list
            r = drv_.run_level(me, store, a["level"], args.work, args.keep_work, args.n_proc)
            print(f"[{a['level']}] ξ_PG {r['xi_PG']:.4f} ± {r.get('xi_PG_spread') or 0:.4f} "
                  f"(McKeon {r['xi_PG_mckeon']:.4f}), ξ_MGb {r['xi_MGb']:.4f} "
                  f"± {r.get('xi_MGb_spread') or 0:.4f} (McKeon {r['xi_MGb_mckeon']:.4f}), "
                  f"steps {r['steps']}, converged {r['converged']}", flush=True)
    rich = analyse(store.levels())
    if rich:
        store.put_extra("richardson", rich)
    for row in recheck(store.data):
        print(json.dumps(row, ensure_ascii=False))
    return rich


if __name__ == "__main__":
    main()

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
Turbulent flow through a 90° bend, RANS k-ω SST, against the PTB LDA
measurements (decision 0012, task 0050).

    python3 validation/turbulent_bend/run.py --np 4             # k = 1, 2, 3
    python3 validation/turbulent_bend/run.py --levels 1 --np 4

or one level: ``python3 -m validation run turbulent_bend --level fixed_k1``.

**The rig** (Straka et al. 2020, as Ekat et al. 2023 report it): water at
30 °C, D = 0.1 m, w_vol = 0.40035 m/s, Re = 50 000; a 90° bend of
curvature radius 1.425 D after about 95 D of straight pipe; the axial
velocity w on the horizontal line through the axis at six planes, 2.43 to
30.82 D after the bend (``reference/lda_fig3.json``, read from their
Fig. 3's vector paths).

**The network.**  7 D of straight pipe, the bend, 32 D of straight pipe
at the same axial cell, then 10 D with the axial cells growing 4× to the
outlet (the paper's 42 D downstream).  The section: n_arc 8, the wall
cell 50 viscous units high at the design u_τ, the ring's radial growth at
most 1.15 (as task 0049's wall-function cases), an axial cell of D/4;
``refined(k)`` scales every count by k.

**The inlet** is fully developed: a precursor, the periodic pipe of task
0049 on the same section at the same k, solved first; its cell values of
U, k and ω are mapped face by face onto the bend's inlet (the sections
are identical, so each inlet face's centre is a precursor cell's centre
projected, to rounding).

**Model:** task 0049's gated wall-function set: k-ω SST, ``kqRWall``,
``omegaWall`` and Spalding's ``nutUSpaldingWallFunction`` (y⁺ 50 at k = 1,
about 17 at k = 3: Spalding's law holds across the buffer layer).
``potentialFoam`` starts the field; steady ``simpleFoam`` to residuals.

**Quantities.**
- w / U_b at the 19 LDA points of each plane, from the cell values in a
  slab two axial cells thick about the plane (linear in 3-D);
- the RMS difference from the LDA over those points (the gate: 10 % of
  w_vol at the finest level), and the side of the peak (the gate: the
  measured side, the outer wall, at every plane);
- the bend's loss coefficient K: the drop in area-mean pressure between
  1 D before the bend and 30 D after it, less the straight pipe's
  friction over the same axial length (f from the precursor), over
  ½ U_b²; reported with GCI, no gate.

Run as stages (task 0213, on 0198's):

========  ======================  ===============================================
stage     code                    writes
========  ======================  ===============================================
mesh      ``mesh.py``             ``mesh/{bend,precursor}.msh`` (and a mapped
                                  start's ``mesh/source_*.msh``),
                                  ``mesh/meshes.json``, ``mesh.json``
setup     ``openfoam.py``         ``precursor/``, ``bend/`` (a time-accurate
                                  level's under ``level/``, ``source/``),
                                  ``setup.json``
run       ``openfoam.py``         ``run.json`` (``source.json``)
extract   ``openfoam.py``         ``samples/{planes,k_slabs}{,_mean}.csv``
evaluate  ``quantities.py``       ``level.json`` (and ``extra.json``)
plot      ``quantities.py``       ``plots/planes.png``
========  ======================  ===============================================

Levels: ``k<k>``, ``fixed_k<k>``, ``fixed25_k<k>``, ``simplec_k<k>``
(steady, k = 1 … 4) and ``transient_fixed_k<k>`` (time-accurate, task
0190; volunteers run k = 3).  ``--transient`` runs the time-accurate and
LTS studies stored as extras.

OpenFOAM v2406 in Docker by default.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hexmesh.study import openfoam as of                          # noqa: E402


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


conv = _load("convergence", "validation/tools/convergence.py")     # richardson() (task 0089)
stored = _load("stored", "validation/tools/results.py")            # results.json (task 0093)
house = _load("housekeeping", "validation/tools/housekeeping.py")     # clean-up that never stops a run (task 0208)
st = _load("stages", "validation/tools/stages.py")
drv_ = _load("driver", "validation/tools/driver.py")               # the interface (task 0213)
mesh_ = _load("turbulent_bend_mesh", "validation/turbulent_bend/mesh.py")
foam_ = _load("turbulent_bend_openfoam", "validation/turbulent_bend/openfoam.py")
qty = foam_.qty

# --- re-exported: the names tools and tests take from this driver ------------------
D, R, U_B, RE, NU, R_K = mesh_.D, mesh_.R, mesh_.U_B, mesh_.RE, mesh_.NU, mesh_.R_K
UPSTREAM, DOWNSTREAM, TAIL, PRECURSOR = mesh_.UPSTREAM, mesh_.DOWNSTREAM, mesh_.TAIL, mesh_.PRECURSOR
N_ARC, WALL_YPLUS, AXIAL, LEVELS = mesh_.N_ARC, mesh_.WALL_YPLUS, mesh_.AXIAL, mesh_.LEVELS
REFINED, FIXED, FIXED25, SIMPLEC = mesh_.REFINED, mesh_.FIXED, mesh_.FIXED25, mesh_.SIMPLEC
FAMILIES, PREFIX, STUDIES, level_name = mesh_.FAMILIES, mesh_.PREFIX, mesh_.STUDIES, mesh_.level_name
assembly, precursor, spec, first_cell, meshes = (mesh_.assembly, mesh_.precursor, mesh_.spec,
                                                 mesh_.first_cell, mesh_.meshes)
PLANES, RMS_GATE, F_GATE, REFERENCE, START = qty.PLANES, qty.RMS_GATE, qty.F_GATE, qty.REFERENCE, qty.START
K_BEFORE, K_AFTER, K_LENGTH, FLOW_THROUGH = qty.K_BEFORE, qty.K_AFTER, qty.K_LENGTH, qty.FLOW_THROUGH
ito_k, k_of, k_slabs, plane_points = qty.ito_k, qty.k_of, qty.k_slabs, qty.plane_points
BEND_START, CENTRE, AXIS_X, BEND_END_Y = qty.BEND_START, qty.CENTRE, qty.AXIS_X, qty.BEND_END_Y
END_TIME, CHUNK_STEPS, VOLUNTEER_CHUNK = foam_.END_TIME, foam_.CHUNK_STEPS, foam_.VOLUNTEER_CHUNK
transient_run, histories, empty_series, _history = (foam_.transient_run, foam_.histories,
                                                    foam_.empty_series, foam_._history)
_pimple_control, settledness, steadiness, spectrum = (foam_._pimple_control, foam_.settledness,
                                                      foam_.steadiness, foam_.spectrum)
results, geometry = foam_.results, foam_.geometry


# --- the driver interface (validation/tools/driver.py, task 0213) ------------------

CASE = "turbulent_bend"
#: the steady levels of every family, k = 1 … 4, and the time-accurate
#: ones (task 0190), each mapped from the level below
LEVEL_ARGS = {
    **{level_name(k, fam): {"level": level_name(k, fam), "k": k, "family": fam,
                            "accurate": False}
       for fam in STUDIES for k in (1, 2, 3, 4)},
    **{f"transient_fixed_k{k}": {"level": f"transient_fixed_k{k}", "k": k, "family": FIXED,
                                 "accurate": True, "variant": "time_accurate"}
       for k in (1, 2, 3, 4)},
}
#: ``python3 -m validation run turbulent_bend --level L`` reproduces the
#: stored level when these are within these relative tolerances (stored
#: at full precision on v2406)
REPRODUCE = {"k_bend": 1e-6}
MSH = mesh_.MSH
_SAMPLES = ("samples/planes.csv", "samples/k_slabs.csv",
            "samples/planes_mean.csv", "samples/k_slabs_mean.csv")
FILES = {
    "mesh": ((), (MSH, mesh_.MESHES, "mesh.json")),
    "setup": ((mesh_.MESHES, MSH), ("setup.json",)),
    "run": (("setup.json",), ("run.json",)),
    "extract": (("setup.json", "run.json"), (*_SAMPLES, "samples/precursor.csv",
                                              "samples/inlet.csv", "solver.json")),
    "evaluate": ((*_SAMPLES[:2], "samples/precursor.csv", mesh_.MESHES), ("level.json",)),
    "plot": (("level.json",), ("plots/planes.png",)),
}
#: evaluate's optional files: the averaged fields' samples, our solver's
#: facts (checkMesh, the run's record), the time-accurate levels' record
#: (they need it) and a mapped start's source record (task 0200: a steady
#: level evaluates from samples and the mesh stage's record alone)
OPTIONAL = {"evaluate": (*_SAMPLES[2:], "samples/inlet.csv", "solver.json", "run.json",
                         "source.json")}
_QTY = st.code(HERE / "quantities.py", HERE / "problem.json", HERE / "reference" / "lda_fig3.json",
               ROOT / "validation/turbulent_pipe/mesh.py")
_OF = st.code(HERE / "openfoam.py", ROOT / "hexmesh/study/openfoam.py",
              ROOT / "validation/tools/march.py",
              ROOT / "validation/turbulent_pipe/openfoam.py", *_QTY)
SOURCES = {"mesh": st.code(HERE / "mesh.py", HERE / "problem.json",
                           ROOT / "validation/turbulent_pipe/mesh.py", ROOT / "hexmesh"),
           "setup": _OF, "run": _OF, "extract": _OF, "evaluate": _QTY, "plot": _QTY}


def _self():
    """This driver as the interface's functions take it."""
    import types
    return types.SimpleNamespace(**globals())


def mesh(lv) -> None:
    a = lv.args
    mesh_.mesh(lv.dir, a["k"], a["family"],
               source_k=a["k"] - 1 if a["accurate"] and a["k"] > 1 else None)


def setup(lv) -> None:
    foam_.setup(lv.dir, lv.args)


def run(lv) -> None:
    foam_.run(lv.dir, lv.args, lv.n_proc)


def extract(lv) -> None:
    foam_.extract(lv.dir, lv.args, qty.PROBLEM, st.write_samples)


def evaluate(lv) -> None:
    qty.evaluate(lv.dir, lv.args, st.read_samples, stored._finite)


def plot(lv) -> None:
    qty.plot(lv.dir)


#: the level ``compare`` and ``bundle`` take by default: the plane gates are
#: on the finest time-accurate level (design answers Q5, Q6)
COMPARE_LEVEL = "transient_fixed_k2"
#: the bundle README's word on the levels
COMPARE_NOTE = ("The gates are on the time-accurate levels (`transient_fixed_k1`, "
                "`transient_fixed_k2`): the precursor's f at each, the planes' RMS and peak "
                "side at the finer, k = 2 (450 000 cells; 5.3 h on 4 cores here).  Give the "
                "final fields' samples; the averaged ones (`*_mean.csv`) are reported, not "
                "gated.  `transient_fixed_k1` (59 200 cells) alone is a cheaper check: its "
                "values beside ours, and the verdict incomplete.")
#: the levels the gates are judged on (``compare`` judges them on the user's alone)
GATE_LEVELS = ("transient_fixed_k1", "transient_fixed_k2")
#: each level's values ``compare`` shows beside ours
LEVEL_ERRORS = ("k_bend", "precursor.f_err_mckeon")


def stored_level(data: dict, name: str) -> dict | None:
    """Level *name*'s stored values in REPRODUCE's terms: a level's, or a
    time-accurate run's record (kept under ``extra``) as its values."""
    got = next((lv for lv in data["levels"] if lv["name"] == name), None)
    if got is None and isinstance(data.get("extra", {}).get(name), dict) \
            and "final" in data["extra"][name]:
        got = accurate_values(data["extra"][name])
    return got


def reference(args: dict) -> tuple[list[str], list[list]]:
    """The LDA profiles as a table, for the bundle (the same at every level)."""
    return qty.reference_table()


def transient(k: int, fam: str, work: Path, n_proc: int, *, lts: bool = False,
              ddt_corr: bool = True, **kw) -> dict:
    """:func:`transient_run` in ``work/<level>_transient`` (``_lts``,
    ``_noddtcorr``), meshed and set up there first."""
    d = work / (f"{level_name(k, fam)}_{'lts' if lts else 'transient'}"
                f"{'' if ddt_corr else '_noddtcorr'}")

    def make_setup(dd: Path) -> None:
        mesh_.mesh(dd, k, fam)
        recs = json.loads((dd / mesh_.MESHES).read_text(encoding="utf-8"))
        foam_.setup_case(dd, recs["bend"], recs["precursor"], dd)
    return transient_run(d, k, fam, n_proc, lts=lts, ddt_corr=ddt_corr, make_setup=make_setup,
                         **kw)


# --- the families -----------------------------------------------------------------

def family(levels: list[dict], name: str) -> list[dict]:
    """*levels* of one family, coarse to fine (levels stored before the
    fixed-wall family have no ``family``: ``refined(k)``)."""
    return sorted((lv for lv in levels if lv.get("family", REFINED) == name),
                  key=lambda r: r["k"])


# --- analysis -------------------------------------------------------------------------

#: the convergence quantities: K, and the peak w at two planes
SERIES = ("k_bend", "peak_w_2.43", "peak_w_10.7")


def _series(lv: dict, q: str) -> float:
    if q.startswith("peak_w_"):
        return lv["planes"][q[len("peak_w_"):]]["peak_w"]
    return lv[q]


def analyse(levels: list[dict], name: str = REFINED) -> dict:
    """Richardson / GCI on :data:`SERIES` over k = 1, 2, 3 of family
    *name*.  ``refined(k)`` nests (spacing ratios 2 and 1.5); the
    fixed-wall levels don't, so their ratios are the representative cell
    size's, h = (V/N)^(1/3) (Celik et al. 2008), from the cell counts."""
    rows = [r for r in family(levels, name) if r["k"] in (1, 2, 3)]
    if len(rows) != 3:
        return {}
    if name == REFINED:
        r21, r32 = 1.5, 2.0
    else:
        n1, n2, n3 = (r["cells"] for r in rows)
        r21, r32 = (n3 / n2) ** (1 / 3), (n2 / n1) ** (1 / 3)
    return {q: conv.richardson(*(_series(r, q) for r in rows), r21=r21, r32=r32)
            for q in SERIES}


def accurate(data: dict) -> list[dict]:
    """The time-accurate levels (``transient_fixed_k<k>``, design answers
    Q5, Q6), coarse to fine: each with ``k``, ``precursor`` and ``final``."""
    ex = data.get("extra", {})
    by_k = {r["k"]: r for n, r in ex.items() if re.fullmatch(r"transient_fixed_k\d", n)}
    by_k.update({lv["k"]: lv for lv in data["levels"]      # a volunteer's, merged (task 0190)
                 if re.fullmatch(r"transient_fixed_k\d", lv["name"])})
    return [by_k[k] for k in sorted(by_k)]


def _re_row(r: dict, tag: str) -> dict:
    """The realised Re of level *r*, gated within RE_LIMIT (decision 0063):
    from its record, or for a level stored before, our runs' inlet."""
    fl = r.get("flow") or qty.realised(r["k"])
    return stored.row(f"realised Re ({tag}k = {r['k']})",
                      gate=f"within {qty.RE_LIMIT:.0%} of {qty.RE:g} (decision 0063)",
                      ok=abs(fl["re_err_signed"]) <= qty.RE_LIMIT,
                      value=f"{fl['re']:.0f} ({fl['re_err_signed']:+.2%})",
                      note=f"from {fl['from']}")


def _recheck_accurate(levels: list[dict]) -> list[dict]:
    """Q6's report: the gates at the finest time-accurate level, f and K
    at each, no GCI from two levels."""
    ref = json.loads(REFERENCE.read_text(encoding="utf-8"))
    out, tag = [], "time-accurate, "
    for r in levels:
        out.append(_re_row(r, tag))
        p = r["precursor"]
        out.append(stored.row(f"precursor f against McKeon ({tag}k = {r['k']})",
                              gate=f"|e| <= {F_GATE:g} (task 0049)",
                              ok=abs(p["f_err_mckeon"]) <= F_GATE,
                              value=f"{p['f_err_mckeon']:+.4f}",
                              note=(f"first-cell y+ {p['yplus_first_mean']:.1f} mean"
                                    if "yplus_first_mean" in p else "")))
    lv = levels[-1]
    fin = lv["final"]
    for z in PLANES:
        pl = fin["planes"][f"{z:g}"]
        theirs = ref["sst_ekat"]["planes"][f"{z:g}"]["rms_vs_lda"]
        out.append(stored.row(f"{z:g} D: RMS of w/w_vol along y = 0 ({tag}k = {lv['k']})",
                              gate=f"<= {RMS_GATE:g}", ok=pl["rms"] <= RMS_GATE,
                              value=f"{pl['rms']:.4f}",
                              note=f"Ekat et al.'s SST: {theirs:.4f}"))
        out.append(stored.row(f"{z:g} D: the peak's side ({tag}k = {lv['k']})",
                              gate="outer wall, as measured",
                              ok=(pl["peak_x_over_r"] < 0) == (pl["lda_peak_x_over_r"] < 0),
                              value=f"x/R {pl['peak_x_over_r']:+.3f}",
                              note=f"LDA x/R {pl['lda_peak_x_over_r']:+.3f}"))
    for r in levels:
        out.append(stored.row(f"K of the bend ({tag}k = {r['k']})",
                              value=f"{r['final']['k_bend']:.4f}",
                              note=f"Ito (1960): {ito_k():.4f}; reported, no gate; two "
                                   "levels, no GCI (Q6)"))
    return out


def recheck(data: dict) -> list[dict]:
    """The gates at the finest stored level (task 0050, design answer
    Q1): the RMS of w along y = 0 within 10 % of w_vol, and the peak on
    the measured side, at each plane; K and the peaks' convergence
    reported (GCI), with the paper's SST RMS beside ours.  Once the
    time-accurate levels are stored the verdict is theirs (Q5, Q6)."""
    if accurate(data):
        return _recheck_accurate(accurate(data))
    ref = json.loads(REFERENCE.read_text(encoding="utf-8"))
    out = []
    # the verdict is on the fixed-wall family once it has levels (design
    # answer Q2); refined(k) is the first study
    # the wall at 25 is a stored test only (Q4: it fails f by construction)
    name = FIXED if family(data["levels"], FIXED) else REFINED
    tag = "" if name == REFINED else f"wall y+ {FAMILIES[name]:g}, "
    for q, r in analyse(data["levels"], name).items():
        out.append(stored.row(f"{q} ({tag}k = 1, 2, 3)", rich=r,
                              note=f"GCI {r['gci_fine']:.2%}" if r["status"] == "converging"
                              else r["note"]))
    rows = family(data["levels"], name)
    if not rows:
        return out
    for r in rows:
        out.append(_re_row(r, tag))
        p = r["precursor"]
        out.append(stored.row(f"precursor f against McKeon ({tag}k = {r['k']})",
                              gate=f"|e| <= {F_GATE:g} (task 0049)",
                              ok=abs(p["f_err_mckeon"]) <= F_GATE,
                              value=f"{p['f_err_mckeon']:+.4f}",
                              note=(f"first-cell y+ {p['yplus_first_mean']:.1f} mean"
                                    if "yplus_first_mean" in p else "")))
    lv = rows[-1]
    for z in PLANES:
        pl = lv["planes"][f"{z:g}"]
        theirs = ref["sst_ekat"]["planes"][f"{z:g}"]["rms_vs_lda"]
        out.append(stored.row(f"{z:g} D: RMS of w/w_vol along y = 0 ({tag}k = {lv['k']})",
                              gate=f"<= {RMS_GATE:g}", ok=pl["rms"] <= RMS_GATE,
                              value=f"{pl['rms']:.4f}",
                              note=f"Ekat et al.'s SST: {theirs:.4f}"))
        out.append(stored.row(f"{z:g} D: the peak's side ({tag}k = {lv['k']})",
                              gate="outer wall, as measured",
                              ok=(pl["peak_x_over_r"] < 0) == (pl["lda_peak_x_over_r"] < 0),
                              value=f"x/R {pl['peak_x_over_r']:+.3f}",
                              note=f"LDA x/R {pl['lda_peak_x_over_r']:+.3f}"))
    out.append(stored.row(f"K of the bend ({tag}k = {lv['k']})", value=f"{lv['k_bend']:.3f}",
                          note=f"Ito (1960): {ito_k():.3f}; reported, no gate (Q1, Q2)"))
    return out


def table(levels: list[dict]) -> str:
    lines = ["| family | k | cells | steps | K | "
             + " | ".join(f"RMS {z:g} D" for z in PLANES) + " |",
             "|---|---|---|---|---|" + "---|" * len(PLANES)]
    for r in [r for f in STUDIES for r in family(levels, f)]:
        lines.append(f"| {r.get('family', REFINED)} | {r['k']} | {r['cells']} | {r['steps']} | "
                     f"{r['k_bend']:.3f} | "
                     + " | ".join(f"{r['planes'][f'{z:g}']['rms']:.4f}" for z in PLANES) + " |")
    return "\n".join(lines)


# --- volunteer runs (validation/volunteer.py; decision 0044, task 0169) -------------


# --- volunteer runs (validation/volunteer.py; decision 0044, task 0169) -------------

def check_level(level: str) -> None:
    """Raise ``ValueError`` unless this driver can build *level*."""
    if level not in LEVEL_ARGS:
        raise ValueError(f"turbulent_bend has no level {level!r}: fixed25_k1 … (the wall cell "
                         "at 25), fixed_k1 … (at 50), k1 … k4 (refined(k)) or "
                         "transient_fixed_k1 … (time-accurate)")


def accurate_values(r: dict) -> dict:
    """A time-accurate level's values for the store: the run's record, and
    at the top what ``check`` compares (task 0190)."""
    return {**r, "k_bend": r["final"]["k_bend"],
            "steps": r["transient_steps"], "converged": r["settled"],   # the contribution's schema
            **{f"rms_{z}": pl["rms"] for z, pl in r["final"]["planes"].items()}}


def recompute(values: dict) -> dict:
    """What a level's stored numbers must equal, from its own values."""
    ref = json.loads(REFERENCE.read_text(encoding="utf-8"))
    out = {"cells": assembly(values["k"], values.get("family", REFINED)).cell_count()}
    planes = values["planes"] if "planes" in values else values["final"]["planes"]
    if "final" in values:                                # time-accurate (task 0190)
        fin = values["final"]
        out["k_bend"] = float(k_of(fin["p_before"], fin["p_after"], values["precursor"]["f"])[1])
    for z, pl in planes.items():
        err = np.array(pl["w_over_ub"], float) - np.array(ref["planes"][z]["w_over_wvol"])
        out[f"rms_{z}"] = float(np.sqrt(np.nanmean(err ** 2)))
    return out


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__.strip().split("\n\n")[0])
    ap.add_argument("--levels", nargs="+", type=int, default=list(LEVELS), choices=(1, 2, 3, 4),
                    help="refinement levels k (refined(k): every count ×k, so 8× the cells "
                         "per doubling); default %(default)s; k = 4 is 3.8 M cells")
    ap.add_argument("--family", choices=STUDIES, default=FIXED,
                    help="fixed_wall_25 / fixed_wall: the wall cell 25 / 50 viscous units high "
                         "at every level, the rest × k (design answers Q2, Q3); refined: "
                         "refined(k), the first study; default %(default)s")
    ap.add_argument("--work", type=Path, default=HERE / "work",
                    help="folder for each level's OpenFOAM cases (default: "
                         "validation/turbulent_bend/work/, not committed); a level's cases "
                         "are deleted once its results are stored, unless --keep-work")
    ap.add_argument("--np", type=int, default=1, dest="n_proc",
                    help="MPI processes per solve (check other runs first, CLAUDE.md)")
    ap.add_argument("--transient", action="store_true",
                    help="pimpleFoam from the steady state, time-averaged until the running "
                         "means settle (design answers Q3, Q4); stored as transient_<level>")
    ap.add_argument("--lts", action="store_true",
                    help="with --transient: local time-stepping (localEuler, design answer "
                         "Q6), stored as lts_<level>")
    ap.add_argument("--no-ddtcorr", action="store_true",
                    help="with --transient: PIMPLE's ddtCorr off (task 0190); stored with the "
                         "suffix _noddtcorr")
    ap.add_argument("--max-flow-throughs", type=float, default=12.0,
                    help="the transient run's limit in flow-throughs (default %(default)s)")
    ap.add_argument("--max-hours", type=float, default=12.0,
                    help="the transient run's limit in wall hours, checked after each "
                         "half flow-through (default %(default)s)")
    stored.add_arguments(ap, HERE)
    stored.add_openfoam_argument(ap, of.V2406)
    args = ap.parse_args(argv)
    of.set_runner(args.openfoam)
    store = stored.Store(args.json, "turbulent_bend")
    store.put_extra("reference", {"lda": str(REFERENCE.relative_to(ROOT).as_posix()),
                                  "planes_D": list(PLANES), "rms_gate": RMS_GATE})
    if args.transient:
        out = {}
        for k in args.levels:
            kind = "lts" if args.lts else "transient"
            tail = "_noddtcorr" if args.no_ddtcorr else ""
            name = f"{kind}_{level_name(k, args.family)}{tail}"
            r = transient(k, args.family, args.work, args.n_proc, lts=args.lts,
                          ddt_corr=not args.no_ddtcorr,
                          max_ft=args.max_flow_throughs, max_hours=args.max_hours)
            store.put_extra(name, r)
            if not args.keep_work:
                house.tidy(args.work / f"{level_name(k, args.family)}_{kind}{tail}")
            sp, mean = r["spectrum"], r["final"]
            peak = ("no peak" if sp["peak_strouhal"] is None else
                    f"peak St {sp['peak_strouhal']:.3f}, x{sp['peak_over_median']:.0f} the median")
            print(f"[{name}] converged {r['settled']} at {r['end_s'] / FLOW_THROUGH:.1f} FT; "
                  f"K {mean['k_bend']:.4f} (range {sp['k_min']:.3f}-{sp['k_max']:.3f}, "
                  f"{peak}); RMS " + ", ".join(f"{z} {v['rms']:.4f}"
                                               for z, v in mean["planes"].items())
                  + f"; {r['wall_s_per_flow_through'] / 3600:.2f} h per flow-through",
                  flush=True)
            out[name] = r
        return out
    for k in args.levels:
        name = level_name(k, args.family)
        r = drv_.run_level(_self(), store, name, args.work, args.keep_work, n_proc=args.n_proc)
        print(f"[{name}] f {r['precursor']['f_err_mckeon']:+.4f} (y+ "
              f"{r['precursor']['yplus_first_mean']:.1f}), K {r['k_bend']:.3f}, RMS "
              + ", ".join(f"{z:g} D {r['planes'][f'{z:g}']['rms']:.4f}" for z in PLANES)
              + f", steps {r['steps']}", flush=True)
    for name in STUDIES:
        rich = analyse(store.levels(), name)
        if rich:
            store.put_extra("richardson" if name == REFINED else f"richardson_{name}", rich)
    print(table(store.levels()))
    return analyse(store.levels(), args.family)


if __name__ == "__main__":
    main()

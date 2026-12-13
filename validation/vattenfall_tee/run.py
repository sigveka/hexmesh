"""
Thermal mixing in the Vattenfall T-junction, LES against the
measurements (task 0120, stage (a)).

    python3 validation/vattenfall_tee/run.py --levels k1 --np 4
    python3 -m validation run vattenfall_tee --level k1 --np 4    # the same, one level

Cold water (9.0 l/s, 19 °C) along the 140 mm main pipe meets hot water
(6.0 l/s, 36 °C) from the 100 mm branch on top; LES (WALE) with
Boussinesq buoyancy, ``buoyantPimpleFoam``; the mean and RMS velocity
downstream (PIV) and the wall temperature (thermocouples) against
Vattenfall's measurements (``data/``).

**Levels** (``mesh.py``): k1, k2, k3, the main pipe's wall-arc cell 9.2,
4.6 and 3.05 mm, each run 30 s, averaged over the last 25 s; and
``k1_smoke``, k1 for 0.5 s averaged over the last 0.2 s, which checks
the stages, not the physics.  k1 runs here (about 16 h at 4 cores); k2
is the volunteer level (task 0202), where the gates are judged; no k3
(task 0120, design's answers 2026-12-12).

**Gates** (``quantities.py``, judged at k2; decision 0073 rule 2: each
band is twice the measurement's own plotted bar):
G1 mean U at 1.6 D, each line: ≥ 80 % of the points within 2 × their
bar; G2 mean T* at the readable thermocouples: ≥ 80 % within 2 × the
bar; G3 RMS T* where the measured RMS is ≥ 5 × its bar: ≥ 80 % within a
factor 2.

**Stages** (task 0213's interface): ``mesh.py``; ``openfoam.py`` (setup,
run, extract); ``quantities.py`` (evaluate).  OpenFOAM v2406 in Docker
by default: v1912's buoyant solvers diverge on non-orthogonal meshes.
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hexmesh.study.openfoam import V2406, set_runner          # noqa: E402


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


stored = _load("stored", ROOT / "validation/tools/results.py")
house = _load("housekeeping", ROOT / "validation/tools/housekeeping.py")
st = _load("stages", ROOT / "validation/tools/stages.py")
drv_ = _load("driver", ROOT / "validation/tools/driver.py")
mesh_ = _load("vattenfall_tee_mesh", HERE / "mesh.py")
foam_ = _load("vattenfall_tee_openfoam", HERE / "openfoam.py")
qty = _load("vattenfall_tee_quantities", HERE / "quantities.py")

PROBLEM = qty.PROBLEM
meshes = mesh_.meshes
_T = PROBLEM["time"]
_FULL = {"settle": _T["settle_s"], "end": _T["settle_s"] + _T["average_s"]}

CASE = "vattenfall_tee"
LEVEL_ARGS = {**{f"k{k}": {"level": f"k{k}", "k": k, **_FULL} for k in mesh_.LEVELS},
              "k1_smoke": {"level": "k1_smoke", "k": 1, "settle": 0.3, "end": 0.5}}
DEFAULT_LEVELS = ("k1",)
#: where the gates are judged (task 0120, Q2); the card offers it
GATED_LEVEL = "k2"
VOLUNTEER_LEVELS = ("k2",)
REPRODUCE: dict[str, float] = {}
MSH = mesh_.MSH
_SAMPLES = ("samples/lines.csv", "samples/thermocouples.csv")
FILES = {
    "mesh": ((), (MSH, "mesh.json")),
    "setup": ((MSH, "mesh.json"), ("case/", "setup.json")),
    "run": (("case/", "setup.json"), ("run.json",)),
    "extract": (("case/", "setup.json", "run.json"), (*_SAMPLES, "solver.json")),
    "evaluate": ((*_SAMPLES, "solver.json", "mesh.json"), ("level.json",)),
    "plot": (("level.json",), ()),
}
OPTIONAL: dict[str, tuple[str, ...]] = {}
_OF = st.code(HERE / "openfoam.py", ROOT / "hexmesh/study/openfoam.py", HERE / "problem.json",
              HERE / "data/inco_ldv.csv", HERE / "data/inho_ldv_u.csv")
_QTY = st.code(HERE / "quantities.py", HERE / "problem.json",
               HERE / "data/downstream_velocity.csv", HERE / "data/downstream_temperature.csv")
SOURCES = {"mesh": st.code(HERE / "mesh.py", HERE / "problem.json", ROOT / "hexmesh"),
           "setup": _OF, "run": _OF, "extract": _OF, "evaluate": _QTY, "plot": _QTY}


def mesh(lv) -> None:
    mesh_.mesh(lv.dir, lv.args)


def setup(lv) -> None:
    foam_.setup(lv.dir, end=lv.args["end"], settle=lv.args["settle"])


def run(lv) -> None:
    foam_.run(lv.dir, lv.n_proc, lv.args["end"], house.remove)


def extract(lv) -> None:
    foam_.extract(lv.dir, st.write_samples)


def evaluate(lv) -> None:
    qty.evaluate(lv.dir, lv.args, st.read_samples)


def plot(lv) -> None:
    """No plot yet: the comparison figures come with the gates."""


def recheck(data: dict) -> list[dict]:
    """G1–G3 at the finest stored level: judged there if it is k2;
    otherwise each row's verdict is reported, noted *reported, k1; the
    gates are judged at k2* (decision 0074), as taylor_bubble reports
    k = 2 against gates set for k = 3.  A coarser level's rows carry no
    verdict.  The smoke level is never stored."""
    levels = sorted((lv for lv in data["levels"] if lv["name"] != "k1_smoke"),
                    key=lambda lv: lv["cells"])
    out = []
    for lv in levels:
        finest = lv is levels[-1]
        note = ("" if lv["name"] == GATED_LEVEL
                else f"reported, {lv['name']}; the gates are judged at {GATED_LEVEL}")
        for g in qty.gates(lv):
            out.append(stored.row(f"{g['gate']} ({lv['name']})", gate=GATE_TEXT[g["gate"][:2]],
                                  ok=g["ok"] if finest else None,
                                  value=f"{g['share']:.0%} of {g['points']}", note=note))
    return out


GATE_TEXT = {"G1": "≥ 80 % of the points within 2 × their plotted bar",
             "G2": "≥ 80 % within 2 × the plotted bar",
             "G3": "≥ 80 % within a factor 2, where the RMS is ≥ 5 × its bar"}


def check_level(level: str) -> None:
    """Raise ``ValueError`` unless the volunteer tool can run *level*."""
    if level not in LEVEL_ARGS or level == "k1_smoke":
        raise ValueError(f"vattenfall_tee has no level {level!r} "
                         f"(levels: {', '.join(n for n in LEVEL_ARGS if n != 'k1_smoke')})")


def recompute(values: dict) -> dict:
    """What a level's stored numbers must equal (the volunteer tool's
    ``check``): its cells; its temperature rows, judged again from their
    own values against ``data/``; and the gates from those rows and the
    velocity summaries (the line samples aren't stored, so G1's shares
    are taken as stored)."""
    tc = {(t["x_D"], t["angle_deg"]): t for t in values["temperature"]}
    nan = float("nan")
    keys = sorted(tc)
    samples = {"x_D": [k[0] for k in keys], "angle_deg": [k[1] for k in keys],
               "Tstar": [next((t["ours"] for t in values["temperature"]
                               if (t["x_D"], t["angle_deg"]) == k and t["quantity"] == "Tmean"), nan)
                         for k in keys],
               "Tstar_rms": [next((t["ours"] for t in values["temperature"]
                                   if (t["x_D"], t["angle_deg"]) == k and t["quantity"] == "Trms"), nan)
                             for k in keys]}
    temperature = qty.temperature(samples)
    return {"cells": mesh_.assembly(values["k"]).cell_count(), "temperature": temperature,
            "gates": qty.gates({**values, "temperature": temperature})}


def _self():
    import types
    return types.SimpleNamespace(**globals())


def main(argv=None) -> list[dict]:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[1].strip())
    ap.add_argument("--levels", nargs="+", default=list(DEFAULT_LEVELS), choices=list(LEVEL_ARGS),
                    help="levels to run (default: %(default)s)")
    ap.add_argument("--np", type=int, default=1, help="MPI processes (default: %(default)s)")
    ap.add_argument("--work", type=Path, default=HERE / "work",
                    help="folder for each level's directory (default: validation/vattenfall_tee/work/, "
                         "not committed); deleted once stored, unless --keep-work")
    stored.add_arguments(ap, HERE)
    stored.add_openfoam_argument(ap, V2406)
    args = ap.parse_args(argv)
    set_runner(args.openfoam)
    args.work.mkdir(parents=True, exist_ok=True)
    store = stored.Store(args.json, CASE)
    return [drv_.run_level(_self(), store, name, args.work, args.keep_work, n_proc=args.np)
            for name in args.levels]


if __name__ == "__main__":
    main()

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
The head prototype measured (task 0270, decision 0086).  Not part of
the test suite.

    python3 benchmarks/head_probe.py                  # every case
    python3 benchmarks/head_probe.py --n_arc 8        # one density
    python3 benchmarks/head_probe.py --json out.json

Each case is a pipe of radius 1 closed by ``HeadProbe`` (a straight of
length 2, then the head), meshed in memory; with ``--shapes``, also a
closed drum (a head prepended at the start too) and a sphere (two heads
on the start interface), fitted, at the first density and one and two
layers.  Over the heads' own cells:
the corner scaled Jacobian (``quality_hex``) minimum, mean and P10, and
gmsh's ``minSICN`` minimum.  Over the mesh:

- ``conformal``: gmsh's ``removeDuplicateNodes`` removes no node;
- ``closed``: every boundary face of the hexes is in a wall group or the
  inlet's open-end group (the head and the straight make one closed
  wall);
- ``cells_match``: ``Assembly.cell_count()`` before meshing equals the
  mesh's hexes;
- ``wall_before`` and ``wall_after``: the largest distance of a head
  wall node from its layer's exact surface (``ProfileWall``), as gmsh
  placed it (the projection's largest move) and after
  ``Assembly.mesh()``'s projection (decision 0015), both over R; after,
  against the meridian sampled 50 times finer than the projector's.

Profiles: hemispherical, 2:1 ellipsoidal, torispherical (ASME flanged
and dished: crown radius D, knuckle radius 6 % of D).  Versions: the
reference head squashed onto the profile (``squash``), and the dial
(``fit``: the inner block's height set so the radial lines leave it at
a cube's angle).  Layers: 1; 2 (fluid, wall 0.1 R); 3 (and insulation
0.2 R).

Writes ``benchmarks/head_probe.json``, keeping the cases a partial run
(``--n_arc``, ``--layers``) leaves out.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]

from hexmesh import Assembly, PipeSpec, Session, Straight  # noqa: E402
from hexmesh.assembly._head_probe import HeadProbe, measure  # noqa: E402

OUT = ROOT / "benchmarks" / "head_probe.json"
PROFILES = ("hemispherical", "ellipsoidal_2_1", "torispherical")
def spec(n_arc: int, layers: int) -> PipeSpec:
    s = PipeSpec(n_arc=n_arc).core("fluid", radius=1.0, n_radial=max(2, n_arc // 2))
    if layers >= 2:
        s = s.shell("wall", dR=0.1, n_radial=2)
    if layers >= 3:
        s = s.shell("insulation", dR=0.2, n_radial=2)
    return s


def build(profile: str, n_arc: int, layers: int, inner: str, shape: str = "pipe") -> Assembly:
    """*shape*: ``pipe`` (a straight closed by a head), ``drum`` (head,
    straight, head: the second head prepended) or ``sphere`` (two heads on
    the start interface, one added, one prepended)."""
    asm = Assembly(spec(n_arc, layers))
    head = HeadProbe(profile=profile, inner=inner)
    end = asm.inlet if shape == "sphere" else asm.add(Straight(2.0, n_layers=n_arc))
    asm.add(end, head)
    if shape != "pipe":
        asm.prepend(head)
    return asm


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--n_arc", type=int, nargs="+", default=[8, 16])
    ap.add_argument("--layers", type=int, nargs="+", default=[1, 2, 3])
    ap.add_argument("--shapes", nargs="+", default=["pipe", "drum", "sphere"])
    ap.add_argument("--json", type=Path, default=OUT)
    args = ap.parse_args(argv)
    warnings.simplefilter("ignore")
    rows = {}
    cases = [(shape, p, inner, n, lay) for shape in args.shapes for p in PROFILES
             for inner in (("squash", "fit") if shape == "pipe" else ("fit",))
             for n in (args.n_arc if shape == "pipe" else args.n_arc[:1])
             for lay in (args.layers if shape == "pipe" else [x for x in args.layers if x <= 2])]
    for shape, profile, inner, n_arc, layers in cases:
        key = f"{profile} {inner} n_arc{n_arc} {layers}layer"
        key = key if shape == "pipe" else f"{shape} {key}"
        t0 = time.perf_counter()
        with Session("head-probe"):
            row = measure(build(profile, n_arc, layers, inner, shape))
        rows[key] = {"shape": shape, "profile": profile, "inner": inner, "n_arc": n_arc,
                     "layers": layers, "seconds": round(time.perf_counter() - t0, 1), **row}
        print(key, json.dumps(row), flush=True)
    old = (json.loads(args.json.read_text(encoding="utf-8"))["cases"]
           if args.json.exists() else {})
    doc = {"task": "0270", "radius": 1.0,
           "torispherical": {"crown": 2.0, "knuckle": 0.12, "unit": "R"},
           "cases": {**old, **rows}}                  # a partial run keeps the other cases
    args.json.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
